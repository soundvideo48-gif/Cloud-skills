#!/usr/bin/env python3
"""Reel Short renderer: turns plan.json into a 9:16 reel in the editorial kinetic style.

usage:
  python render.py PLAN.json                      final render -> <plan dir>/renders/final.mp4
  python render.py PLAN.json --preview            half-res fast render -> renders/preview.mp4
  python render.py PLAN.json --range 0 8          only output seconds 0-8
  python render.py PLAN.json --at 1.2,3.4         stills (output seconds) -> renders/still_*.png
  python render.py PLAN.json --storyboard         one still per shot + per caption -> renders/storyboard.jpg
  python render.py PLAN.json --out my.mp4

All times inside plan.json are SOURCE seconds of the raw A-roll (spine.src) unless noted.
The renderer maps them through spine.keep (the kept ranges, in playback order).
See references/plan-format.md for the plan schema.
"""
import os, sys, json, math, re, argparse, subprocess, hashlib, random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
PRESETS = json.load(open(os.path.join(SKILL, "assets", "presets.json"), encoding="utf-8"))
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp")

# ----------------------------------------------------------------------------- helpers

def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def expo_out(p):
    p = clamp(p)
    return 1.0 if p >= 1 else (1 - 2 ** (-10 * p)) / (1 - 2 ** -10)


def back_out(p, s=1.35):
    p = clamp(p)
    c = s + 1
    return 1 + c * (p - 1) ** 3 + s * (p - 1) ** 2


def ease_in(p):
    p = clamp(p)
    return p * p * p


def smooth(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)


def expo_in(p):
    p = clamp(p)
    return 0.0 if p <= 0 else (2 ** (10 * p - 10) - 2 ** -10) / (1 - 2 ** -10)


def expo_in_out(p):
    p = clamp(p)
    return expo_in(p * 2) / 2 if p < 0.5 else 0.5 + expo_out(p * 2 - 1) / 2


def cubic_in_out(p):
    p = clamp(p)
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


# Shot-to-shot transitions. The style never hard-cuts or dissolves: every shot change is a
# zoom-in, a slide (push) or a shape morph, rendered by compositing the outgoing and incoming shots.
# value = (frames before the cut, frames after the cut) at 30 fps
MOTION = {
    "zoom": (5, 6),         # outgoing zooms in hard with zoom blur, incoming keeps zooming in and settles
    "zoom-soft": (3, 4),    # small version for A-roll jump cuts
    "slide": (5, 6),        # = slide-left
    "slide-left": (5, 6), "slide-right": (5, 6), "slide-up": (5, 6), "slide-down": (5, 6),
    "morph": (6, 9),        # accent shape grows and morphs circle -> squircle -> frame; next shot follows inside it
}
DEFAULT_TRANS = "zoom-soft"


def fade(img, a):
    if a >= 0.999:
        return img
    if a <= 0.001:
        return None
    arr = np.array(img)
    arr[..., 3] = (arr[..., 3].astype(np.float32) * a).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def comp(canvas, img, x, y):
    """alpha-composite img onto canvas at (x,y), clipping at the edges"""
    if img is None:
        return
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    dx, dy = max(0, x), max(0, y)
    w = min(img.width - sx, canvas.width - dx)
    h = min(img.height - sy, canvas.height - dy)
    if w <= 0 or h <= 0:
        return
    canvas.alpha_composite(img, dest=(dx, dy), source=(sx, sy, sx + w, sy + h))


def fast_blur(img, r):
    """cheap large-radius blur: downscale, blur, upscale"""
    if r < 0.6:
        return img
    w, h = img.size
    f = 4 if r > 6 else 2 if r > 2 else 1
    if f == 1:
        return img.filter(ImageFilter.GaussianBlur(r))
    small = img.resize((max(1, w // f), max(1, h // f)), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(r / f))
    return small.resize((w, h), Image.BILINEAR)


def sprite_blur(img, r):
    return img if r < 0.5 else img.filter(ImageFilter.GaussianBlur(r))


def run(cmd):
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        raise SystemExit("ffmpeg failed:\n" + " ".join(cmd) + "\n" + p.stderr.decode("utf-8", "replace")[-3000:])
    return p


def probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                        "-of", "json", path], capture_output=True)
    j = json.loads(p.stdout or b"{}")
    streams = j.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    return {"duration": float(j.get("format", {}).get("duration", 0) or 0),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "has_video": bool(v), "w": v.get("width"), "h": v.get("height")}

# ----------------------------------------------------------------------------- fonts

_FONT_INDEX = None


def font_index():
    global _FONT_INDEX
    if _FONT_INDEX is None:
        dirs = [os.path.join(SKILL, "fonts"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
                r"C:\Windows\Fonts", "/Library/Fonts", os.path.expanduser("~/Library/Fonts"),
                "/System/Library/Fonts", "/usr/share/fonts", os.path.expanduser("~/.fonts")]
        idx = {}
        for d in dirs:
            if not d or not os.path.isdir(d):
                continue
            for root, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith((".ttf", ".otf", ".ttc")):
                        idx.setdefault(f.lower(), os.path.join(root, f))
        _FONT_INDEX = idx
    return _FONT_INDEX


@lru_cache(None)
def resolve_font(spec):
    """spec = a role name from presets.json fonts, a file name, or an absolute path"""
    if os.path.isabs(spec) and os.path.exists(spec):
        return spec
    cands = PRESETS["fonts"].get(spec, [spec]) + PRESETS["fonts"]["regular"]
    idx = font_index()
    for c in cands:
        p = idx.get(c.lower())
        if p:
            return p
    raise SystemExit(f"No font found for '{spec}'. Put a .ttf in {os.path.join(SKILL, 'fonts')}")


@lru_cache(512)
def get_font(path, size):
    return ImageFont.truetype(path, max(6, int(size)))

# ----------------------------------------------------------------------------- style


class Style:
    def __init__(self, plan, W):
        name = plan.get("preset", "lilac-grotesk")
        if name not in PRESETS["presets"]:
            raise SystemExit(f"Unknown preset '{name}'. Options: {', '.join(PRESETS['presets'])}")
        p = dict(PRESETS["presets"][name])
        p.update(plan.get("style", {}))
        self.p = p
        self.k = W / 1080.0
        c = lambda key, d="#FFFFFF": hexrgb(p.get(key, d))
        self.accent, self.accent2, self.extra = c("accent"), c("accent2"), c("extra")
        self.accent_grad = hexrgb(p["accent_grad"]) if p.get("accent_grad") else None
        self.paper, self.ink, self.muted = c("paper"), c("ink"), c("muted")
        self.pill_bg, self.type_bg = c("pill_bg"), c("type_bg")
        self.white = (246, 246, 246)
        f = plan.get("fonts", {})
        self.fonts = {
            "emph": f.get("emph", p.get("emph_font", "wide_heavy")),
            "small": f.get("small", p.get("small_font", "regular")),
            "caps": f.get("caps", p.get("caps_font", "medium")),
            "big": f.get("big", p.get("big_font", "bold")),
            "box": f.get("box", p.get("box_font", "bold")),
            "label": f.get("label", p.get("label_font", "medium")),
            "pill": f.get("pill", p.get("pill_font", "bold")),
            "type": f.get("type", p.get("type_font", "medium")),
            "name": f.get("name", "medium"), "title": f.get("title", "regular"),
            "ghost": f.get("ghost", p.get("ghost_font", "didone")),
            "nametitle": f.get("nametitle", "serif_italic"),
        }
        if p.get("text_mode") == "labels":
            self.fonts["box"] = f.get("box", p.get("emph_font", "cond_bold"))
        s = p.get
        self.size = {"small": s("small_size", 52), "caps": s("caps_size", 34), "emph": s("emph_size", 150),
                     "big": s("big_size", 96), "box": s("box_size", 74), "label": s("label_size", 52),
                     "pill": s("pill_size", s("emph_size", 46) if s("emph_as") == "pill" else 46),
                     "type": s("type_size", 48)}
        self.glow = float(p.get("glow", 0.3))
        self.shade = float(p.get("text_shade", 0.0))  # soft dark halo under captions on video (0 = off)
        self.emph_case = p.get("emph_case", "asis")
        self.emph_anim = p.get("emph_anim", "blur")
        self.all_caps = bool(p.get("all_caps"))
        self.emph_as = p.get("emph_as")
        self.text_mode = p.get("text_mode")
        self.name_style = p.get("name_style", "glass")

    def font(self, role):
        return resolve_font(self.fonts.get(role, role))

    def px(self, role):
        return self.size[role] * self.k

# ----------------------------------------------------------------------------- text sprites


@lru_cache(maxsize=3000)
def text_sprite(text, fpath, size, color, tracking=0.0, glow=None, glow_r=0.0, glow_a=0.0, grad=None, shade=0.0):
    """RGBA image of text. Returns dict(img, ox, by, adv, top, bottom): (ox,by) = baseline origin inside img.
    shade > 0 adds a soft dark halo under the text (readability over bright footage)."""
    f = get_font(fpath, size)
    asc, desc = f.getmetrics()
    if tracking:
        advs = [f.getlength(ch) for ch in text]
        width = sum(advs) + tracking * size * max(0, len(text) - 1)
    else:
        width = f.getlength(text)
    x0, y0, x1, y1 = f.getbbox(text or " ", anchor="ls")
    shade_r = max(3.0, size * 0.16) if shade > 0 else 0.0
    pad = int(size * 0.3 + max(glow_r, shade_r) * 2.5 + 16)
    w = int(math.ceil(max(width, x1))) + 2 * pad - min(0, int(x0))
    h = asc + desc + 2 * pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, by = pad - min(0, int(x0)), pad + asc
    fill = color + (255,)
    if tracking:
        x = ox
        for ch, a in zip(text, advs):
            d.text((x, by), ch, font=f, fill=fill, anchor="ls")
            x += a + tracking * size
    else:
        d.text((ox, by), text, font=f, fill=fill, anchor="ls")
    if grad is not None:  # vertical gradient fill: color at the top -> grad at the bottom
        alpha = img.getchannel("A")
        ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        t = np.clip((ys * h - (by + y0)) / max(1, (y1 - y0)), 0, 1)
        g = np.zeros((h, w, 3), np.float32)
        for i in range(3):
            g[..., i] = color[i] * (1 - t) + grad[i] * t
        img = Image.fromarray(g.astype(np.uint8), "RGB").convert("RGBA")
        img.putalpha(alpha)
    text_a = img.getchannel("A")
    if glow is not None and glow_a > 0:
        a = img.getchannel("A").filter(ImageFilter.GaussianBlur(glow_r))
        a = a.point(lambda v: int(min(255, v * glow_a * 1.8)))
        g = Image.new("RGBA", img.size, glow + (0,))
        g.putalpha(a)
        img = Image.alpha_composite(g, img)
    if shade > 0:
        a = text_a.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(shade_r))
        a = ImageChops.offset(a, 0, int(round(size * 0.03)))
        a = a.point(lambda v: int(min(255, v * shade * 2.2)))
        sh = Image.new("RGBA", img.size, (8, 6, 4, 0))
        sh.putalpha(a)
        img = Image.alpha_composite(sh, img)
    return {"img": img, "ox": ox, "by": by, "adv": width, "top": y0, "bottom": y1}


@lru_cache(maxsize=600)
def box_sprite(text, fpath, size, fill, text_color, radius_k=0.12, padx_k=0.26, pady_k=0.14):
    """solid box with text (highlight box / label strip)."""
    f = get_font(fpath, size)
    adv = f.getlength(text)
    _, ty, _, tb = f.getbbox("Hg", anchor="ls")
    padx, pady = size * padx_k, size * pady_k
    bw, bh = int(adv + 2 * padx), int((tb - ty) + 2 * pady)
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(size * radius_k), fill=fill + (255,))
    by = int(pady - ty)
    d.text((padx, by), text, font=f, fill=text_color + (255,), anchor="ls")
    return {"img": img, "ox": 0, "by": by, "adv": bw, "top": -by, "bottom": bh - by}


def draw_asterisk(d, cx, cy, r, color, width):
    for ang in (0, 60, 120):
        a = math.radians(ang)
        dx, dy = math.cos(a) * r, math.sin(a) * r
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=color, width=width)


@lru_cache(maxsize=300)
def pill_sprite(text, fpath, size, bg, fg, icon=True, show_icon=True):
    f = get_font(fpath, size)
    adv = f.getlength(text)
    _, ty, _, tb = f.getbbox("HG", anchor="ls")
    ph = int((tb - ty) * 2.1)
    ic = int(ph * 0.72) if icon else 0
    gap = int(ph * 0.22)
    padl = int(ph * 0.16) if icon else int(ph * 0.45)
    padr = int(ph * 0.45)
    pw = int(padl + ic + (gap if icon else 0) + adv + padr)
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=bg + (255,))
    if icon and show_icon:
        cx, cy = padl + ic / 2, ph / 2
        d.ellipse([cx - ic / 2, cy - ic / 2, cx + ic / 2, cy + ic / 2], fill=fg + (255,))
        draw_asterisk(d, cx, cy, ic * 0.28, bg + (255,), max(2, int(ic * 0.09)))
    by = int(ph / 2 - (ty + tb) / 2)
    d.text((padl + ic + (gap if icon else 0), by), text, font=f, fill=fg + (255,), anchor="ls")
    return {"img": img, "ox": 0, "by": by, "adv": pw, "top": -by, "bottom": ph - by, "icon_box": (padl, 0, padl + ic, ph)}

# ----------------------------------------------------------------------------- timeline


class Timeline:
    def __init__(self, plan, fps):
        self.fps = fps
        keeps = plan["spine"].get("keep")
        if not keeps:
            keeps = [[0.0, plan["spine"]["_duration"]]]
        self.keeps = [(float(a), float(b)) for a, b in keeps if b - a > 0.02]
        self.offsets, o = [], 0.0
        for a, b in self.keeps:
            self.offsets.append(o)
            o += b - a
        self.duration = o

    def out(self, t):
        """source seconds -> output seconds"""
        for (a, b), o in zip(self.keeps, self.offsets):
            if a - 1e-6 <= t < b:
                return o + (t - a)
        # in a removed gap -> the start of the next kept range (in source order)
        nxt = [(a, o) for (a, b), o in zip(self.keeps, self.offsets) if a > t]
        if nxt:
            return min(nxt)[1]
        return self.duration


def build_spine(plan, plan_dir, W, H, fps, work):
    sp = plan["spine"]
    src = resolve_path(sp["src"], plan_dir)
    info = probe(src)
    sp["_duration"] = info["duration"]
    keeps = sp.get("keep") or [[0.0, info["duration"]]]
    fx, fy = float(sp.get("focus_x", 0.5)), float(sp.get("focus_y", 0.5))
    key = hashlib.md5(json.dumps([src, os.path.getmtime(src), keeps, W, H, fps, fx, fy]).encode()).hexdigest()[:10]
    vout, aout = os.path.join(work, f"spine_{key}.mp4"), os.path.join(work, f"spine_{key}.wav")
    if os.path.exists(vout) and os.path.exists(aout):
        return vout, aout
    print(f"building spine ({len(keeps)} kept ranges)...")
    lines, n = [], len(keeps)
    for i, (a, b) in enumerate(keeps):
        d = b - a
        lines.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}];")
        if info["has_audio"]:
            lines.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,"
                         f"afade=t=in:d=0.012,afade=t=out:st={max(0.0, d - 0.014):.3f}:d=0.014[a{i}];")
    if info["has_audio"]:
        lines.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac];")
    else:
        lines.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vc];")
    lines.append(f"[vc]fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,"
                 f"crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy},setsar=1[vo]")
    script = os.path.join(work, f"spine_{key}.txt")
    open(script, "w", encoding="utf-8").write("\n".join(lines))
    tail = ["-map", "[vo]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", vout]
    if info["has_audio"]:
        tail += ["-map", "[ac]", "-ar", "48000", "-ac", "2", aout]
    # ffmpeg >= 7 reads option values from files with "-/option"; older builds use -filter_complex_script
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-/filter_complex", script] + tail, capture_output=True)
    if p.returncode != 0:
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex_script", script] + tail)
    if not info["has_audio"]:
        total = sum(b - a for a, b in keeps)
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", aout])
    return vout, aout


def resolve_path(p, plan_dir):
    if not p:
        return p
    p = os.path.expandvars(os.path.expanduser(p))
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(plan_dir, p))

# ----------------------------------------------------------------------------- frame readers


class Reader:
    """sequential ffmpeg frame reader with random access fallback; cover-crops to (w,h)"""

    def __init__(self, path, w, h, fps, fx=0.5, fy=0.5, loop=False):
        self.path, self.w, self.h, self.fps, self.fx, self.fy, self.loop = path, int(w), int(h), fps, fx, fy, loop
        self.is_image = path.lower().endswith(IMG_EXT)
        self.proc, self.next_n, self.last = None, None, None
        self.dur = None
        if self.is_image:
            im = Image.open(path)
            # keep transparency so PNG cut-outs work as media with style "plain"
            has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
            im = im.convert("RGBA" if has_alpha else "RGB")
            iw, ih = im.size
            s = max(self.w / iw, self.h / ih)
            im = im.resize((max(self.w, int(round(iw * s))), max(self.h, int(round(ih * s)))), Image.LANCZOS)
            x = int((im.width - self.w) * fx)
            y = int((im.height - self.h) * fy)
            self.last = np.asarray(im.crop((x, y, x + self.w, y + self.h)))

    def _open(self, t):
        self.close()
        if self.dur is None:
            self.dur = probe(self.path)["duration"] or 1e9
        if self.loop and self.dur:
            t = t % self.dur
        vf = (f"scale={self.w}:{self.h}:force_original_aspect_ratio=increase,"
              f"crop={self.w}:{self.h}:(iw-{self.w})*{self.fx}:(ih-{self.h})*{self.fy},fps={self.fps}")
        self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", self.path, "-vf", vf,
                                      "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=self.w * self.h * 3 * 2)
        self.next_n = int(round(t * self.fps))

    def _read(self):
        n = self.w * self.h * 3
        buf = self.proc.stdout.read(n) if self.proc else b""
        if len(buf) < n:
            if self.loop and self.dur:
                self._open(0.0)
                buf = self.proc.stdout.read(n)
            if len(buf) < n:
                return self.last if self.last is not None else np.zeros((self.h, self.w, 3), np.uint8)
        return np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)

    def frame(self, t):
        if self.is_image:
            return self.last
        n = int(round(max(0.0, t) * self.fps))
        if self.proc is None or n < self.next_n or n > self.next_n + 45:
            self._open(n / self.fps)
        while self.next_n < n:
            self.last = self._read()
            self.next_n += 1
        if self.next_n == n:
            self.last = self._read()
            self.next_n += 1
        return self.last

    def close(self):
        if self.proc:
            try:
                self.proc.kill()
                self.proc.stdout.close()
            except Exception:
                pass
        self.proc = None


class ReaderPool:
    def __init__(self, fps):
        self.fps, self.pool = fps, {}

    def get(self, path, w, h, fx=0.5, fy=0.5, loop=False):
        key = (path, int(w), int(h), round(fx, 3), round(fy, 3), loop)
        if key not in self.pool:
            if not os.path.exists(path):
                raise SystemExit(f"Media not found: {path}")
            self.pool[key] = Reader(path, w, h, self.fps, fx, fy, loop)
        return self.pool[key]

    def close(self):
        for r in self.pool.values():
            r.close()

# ----------------------------------------------------------------------------- the renderer


class Renderer:
    def __init__(self, plan, plan_dir, W, H, fps, work):
        self.plan, self.dir, self.W, self.H, self.fps = plan, plan_dir, W, H, fps
        self.S = Style(plan, W)
        self.k = self.S.k
        self.spine_v, self.spine_a = build_spine(plan, plan_dir, W, H, fps, work)
        self.tl = Timeline(plan, fps)
        self.dur = self.tl.duration
        self.nframes = int(round(self.dur * fps))
        self.readers = ReaderPool(fps)
        self.media = {k: resolve_path(v, plan_dir) for k, v in plan.get("media", {}).items()}
        self._prep_shots()
        self._prep_captions()
        self._prep_misc()
        # precomputed layers
        g0 = float(plan.get("gradient", {}).get("start", 0.58)) if isinstance(plan.get("gradient"), dict) else 0.58
        gs = float(plan.get("gradient", {}).get("strength", 0.82)) if isinstance(plan.get("gradient"), dict) else 0.82
        ys = np.linspace(0, 1, H, dtype=np.float32)
        ramp = np.clip((ys - g0) / (1 - g0), 0, 1)
        self.grad_mult = (1 - gs * (ramp * ramp * (3 - 2 * ramp)))[:, None, None].astype(np.float32)
        self.grad_y0 = int(g0 * H)
        rng = np.random.default_rng(7)
        self.noise = [rng.normal(0, 1, (H, W)).astype(np.float32) for _ in range(3)]
        self._bg_cache, self._layer_cache = {}, {}

    # ---------------- preparation
    def m(self, src_id):
        p = self.media.get(src_id, src_id)
        return resolve_path(p, self.dir)

    def _prep_shots(self):
        fps, tl = self.fps, self.tl
        shots = []
        for s in self.plan.get("shots", []):
            s = dict(s)
            if s.get("time") == "output":
                s["o0"], s["o1"] = float(s["t0"]), float(s["t1"])
            else:
                s["o0"], s["o1"] = tl.out(float(s["t0"])), tl.out(float(s["t1"]))
            if s["o1"] - s["o0"] >= 0.5 / fps:
                shots.append(s)
        shots.sort(key=lambda s: s["o0"])
        filled, cur = [], 0.0
        for s in shots:
            if s["o0"] > cur + 0.5 / fps:
                filled.append({"kind": "aroll", "o0": cur, "o1": s["o0"], "auto": True})
            s["o0"] = max(s["o0"], cur)
            if s["o1"] > s["o0"]:
                filled.append(s)
                cur = s["o1"]
        if cur < self.dur - 0.5 / fps:
            filled.append({"kind": "aroll", "o0": cur, "o1": self.dur, "auto": True})
        for s in filled:
            s["f0"], s["f1"] = int(round(s["o0"] * fps)), int(round(s["o1"] * fps))
        self.shots = [s for s in filled if s["f1"] > s["f0"]]
        # transitions at shot starts: one motion part (zoom / slide / morph: composites both shots)
        # plus optional accents joined with "+", e.g. "zoom+flash". No trans -> DEFAULT_TRANS, never a hard cut.
        self.trans, self.motions = [], []
        hook = self.plan.get("hook")
        sc = fps / 30.0
        for i, s in enumerate(self.shots):
            tr = s.get("trans")
            if tr is None:
                tr = "defocus" if (i == 0 and hook is not None) else (DEFAULT_TRANS if i > 0 else None)
            parts = [x.strip() for x in str(tr).split("+") if x.strip()] if tr else []
            s["_parts"] = parts
            for x in parts:
                if x in MOTION:
                    if i == 0:
                        continue
                    pre, post = MOTION[x]
                    prev = self.shots[i - 1]
                    pre = max(1, min(int(round(pre * sc)), (prev["f1"] - prev["f0"]) // 2))
                    post = max(1, min(int(round(post * sc)), (s["f1"] - s["f0"]) // 2))
                    self.motions.append({"kind": x, "c": s["f0"], "w0": s["f0"] - pre, "w1": s["f0"] + post,
                                         "a": i - 1, "b": i})
                elif x != "cut":
                    self.trans.append((s["f0"], x, i))

    def shot_at(self, f):
        for s in self.shots:
            if s["f0"] <= f < s["f1"]:
                return s
        return self.shots[-1]

    def _prep_captions(self):
        fps, tl, S = self.fps, self.tl, self.S
        caps = []
        lead = 2.0 / fps
        raw = self.plan.get("captions", [])
        for ci, c in enumerate(raw):
            words = [dict(w) for w in c.get("words", []) if str(w.get("w", "")).strip()]
            if not words:
                continue
            for w in words:
                w["o"] = max(0.0, tl.out(float(w["t"])) - lead)
            if c.get("style") == "chunk":
                for w in words:
                    w["o"] = words[0]["o"]
            # hook hold: nothing lands while the opening defocus-in is still blurry
            if self.trans and self.trans[0][0] == 0 and self.trans[0][1] == "defocus":
                for w in words:
                    w["o"] = max(w["o"], 7.0 / fps)
            o0 = min(w["o"] for w in words)
            last_e = tl.out(float(words[-1].get("e", float(words[-1]["t"]) + 0.4)))
            nxt = raw[ci + 1]["words"][0]["t"] if ci + 1 < len(raw) and raw[ci + 1].get("words") else None
            if "t1" in c:
                o1 = tl.out(float(c["t1"])) - lead
            elif nxt is not None:
                o1 = min(tl.out(float(nxt)) - lead, last_e + 1.2)
            else:
                o1 = last_e + 0.6
            o1 = max(o1, max(w["o"] for w in words) + 4 / fps)
            cap = dict(c)
            cap["words"], cap["o0"], cap["o1"] = words, o0, min(o1, self.dur)
            caps.append(cap)
        self.captions = caps
        self._layouts = {}

    def _prep_misc(self):
        tl, p = self.tl, self.plan
        self.hook = None
        if p.get("hook"):
            h = p["hook"]
            self.hook = dict(h, o0=tl.out(float(h.get("t0", 0))), o1=tl.out(float(h.get("t1", 2.5))))
        self.nametag = None
        if p.get("nametag") and p["nametag"].get("name"):
            n = p["nametag"]
            o0 = tl.out(float(n.get("t0", 0.1)))
            o1 = tl.out(float(n["t1"])) if "t1" in n else (self.hook["o1"] if self.hook else o0 + 2.8)
            self.nametag = dict(n, o0=o0, o1=o1)
        self.ghosts = [dict(g, o0=tl.out(float(g["t0"])), o1=tl.out(float(g["t1"]))) for g in p.get("ghost", [])]
        self.header = p.get("header")

    # ---------------- caption layout
    def scheme_at(self, o):
        s = self.shot_at(int(o * self.fps))
        if s["kind"] in ("design",):
            bg = s.get("bg", "paper")
            dark = bg in ("black", "sky", "blueprint") or str(bg).startswith("image")
            if bg == "paper" and sum(self.S.paper) < 200:
                dark = True
            return "video" if dark else "paper", s
        return "video", s

    def role_of(self, w):
        S = self.S
        role = w.get("role", "small")
        if role == "emph" and S.emph_as == "pill":
            role = "pill"
        if S.text_mode == "labels":
            role = {"small": "label", "emph": "box", "caps": "label"}.get(role, role)
        return role

    def word_text(self, w, role):
        t = str(w["w"]).strip()
        if role in ("caps",) or (self.S.all_caps and role in ("small", "label", "big", "pill", "box")):
            t = t.upper()
        if role == "emph":
            t = {"lower": t.lower(), "upper": t.upper()}.get(self.S.emph_case, t)
            if self.S.emph_case == "lower" and re.match(r"^[A-Z]{2,}", str(w["w"])):
                t = str(w["w"])  # keep acronyms
            if w.get("keep_case"):
                t = str(w["w"]).strip()  # proper names, God, Jesus keep their capitals
        if role == "pill":
            t = t.upper()
        return t

    def token_sprite(self, role, text, scheme, size_mul=1.0):
        S, k = self.S, self.k
        video = scheme == "video"
        if role == "emph":
            col = S.accent if video else S.accent2
            glow = col if (video and S.glow > 0) else None
            grad = S.accent_grad if (video and S.accent_grad) else None
            sz = S.px("emph") * size_mul
            return text_sprite(text, S.font("emph"), int(sz), col, 0.0, glow, 16 * k if glow else 0.0, S.glow, grad,
                               S.shade * 0.7 if video else 0.0)
        shade = S.shade if video else 0.0
        if role == "caps":
            col = S.white if video else S.muted
            return text_sprite(text, S.font("caps"), int(S.px("caps") * size_mul), col, 0.32, shade=shade)
        if role == "big":
            col = S.white if video else S.ink
            return text_sprite(text, S.font("big"), int(S.px("big") * size_mul), col, shade=shade)
        if role == "box":
            return box_sprite(text, S.font("box"), int(S.px("box") * size_mul), S.accent2, (255, 255, 255))
        if role == "label":
            fill = S.type_bg if video else S.ink
            return box_sprite(text, S.font("label"), int(S.px("label") * size_mul), fill, (255, 255, 255), 0.06, 0.22, 0.16)
        if role == "pill":
            return pill_sprite(text, S.font("pill"), int(S.px("pill") * size_mul), S.pill_bg, S.accent2, True)
        col = S.white if video else S.ink
        return text_sprite(text, S.font("small"), int(S.px("small") * size_mul), col, shade=shade)

    def layout(self, ci, o=None):
        """layout of caption ci for the shot under time o (text re-lays itself when the scene changes under it)"""
        cap = self.captions[ci]
        o = cap["o0"] + 4.0 / self.fps if o is None else o
        scheme, shot = self.scheme_at(max(o, cap["o0"] + 3.0 / self.fps) if o < cap["o0"] + 3.0 / self.fps else o)
        key = (ci, id(shot))
        if key in self._layouts:
            return self._layouts[key]
        W, H, k = self.W, self.H, self.k
        if cap.get("scheme"):
            scheme = cap["scheme"]
        maxw = W * float(cap.get("max_width", 0.86))
        # build tokens, merging consecutive box / pill / label words into one strip
        toks = []
        for w in cap["words"]:
            role = self.role_of(w)
            text = self.word_text(w, role)
            if toks and role in ("box", "pill", "label") and toks[-1]["role"] == role and not w.get("br") and not w.get("split"):
                toks[-1]["parts"].append((text, w["o"]))
                continue
            toks.append({"role": role, "parts": [(text, w["o"])], "w": w, "o": w["o"],
                         "br": bool(w.get("br")), "inline": bool(w.get("inline")), "size": float(w.get("size", 1.0)),
                         "count": w.get("count"), "dots": w.get("dots")})
        # design scenes use bigger type (the poster is the picture); override per shot with text_scale
        dscale = float(shot.get("text_scale", 1.35 if shot["kind"] == "design" else 1.0))
        for t in toks:
            t["size"] *= dscale
            full = " ".join(p for p, _ in t["parts"])
            t["text"] = full
            sp = self.token_sprite(t["role"], full, scheme, t["size"])
            # auto-shrink a single oversized word
            if sp["adv"] > maxw and len(full) > 0:
                t["size"] *= maxw / sp["adv"] * 0.98
                sp = self.token_sprite(t["role"], full, scheme, t["size"])
            t["sp"] = sp
        # lines
        lines, cur, curw, prev_big = [], [], 0.0, False
        for t in toks:
            big = t["role"] in ("emph", "box", "pill", "big") and not t["inline"]
            gap = self._gap(t, cur[-1]) if cur else 0
            newline = bool(cur) and (t["br"] or (big and not (prev_big and t["role"] == cur[-1]["role"] == "emph"))
                                     or (prev_big and not big and not t["inline"]) or curw + gap + t["sp"]["adv"] > maxw)
            if newline:
                lines.append(cur)
                cur, curw, gap = [], 0.0, 0
            cur.append(t)
            curw += gap + t["sp"]["adv"]
            prev_big = big
        if cur:
            lines.append(cur)
        # vertical metrics
        align = cap.get("align", "center")
        pos = cap.get("pos")
        if pos is None:
            if shot["kind"] == "design":
                pos = shot.get("text_pos", 0.22 if shot.get("media") else 0.46)
            else:
                pos = 0.615
        L = []
        for ln in lines:
            top = min(t["sp"]["top"] for t in ln)
            bot = max(t["sp"]["bottom"] for t in ln)
            width = sum(t["sp"]["adv"] for t in ln) + sum(self._gap(a, b) for a, b in zip(ln, ln[1:]))
            L.append({"toks": ln, "top": top, "bot": bot, "w": width, "fs": max(self._fs(t) for t in ln)})
        total, ys = 0.0, []
        for i, ln in enumerate(L):
            if i:
                total += 0.14 * min(ln["fs"], L[i - 1]["fs"])
            ys.append(total - ln["top"])  # baseline relative to block top
            total += ln["bot"] - ln["top"]
        y_top = pos * H - total / 2
        y_top = clamp(y_top, 0.06 * H, 0.94 * H - total)
        margin = W * (1 - float(cap.get("max_width", 0.86))) / 2
        x_anchor = cap.get("x")
        for ln, yb in zip(L, ys):
            if align == "left":
                x = (x_anchor * W) if x_anchor is not None else margin
            elif align == "right":
                x = W - margin - ln["w"]
            else:
                x = (W - ln["w"]) / 2
            for i, t in enumerate(ln["toks"]):
                if i:
                    x += self._gap(t, ln["toks"][i - 1])
                t["x"], t["y"] = x, y_top + yb
                x += t["sp"]["adv"]
        lay = {"toks": toks, "scheme": scheme, "cx": W / 2, "cy": y_top + total / 2}
        self._layouts[key] = lay
        return lay

    def _fs(self, t):
        r = t["role"]
        base = {"emph": "emph", "caps": "caps", "big": "big", "box": "box", "label": "label", "pill": "pill"}.get(r, "small")
        return self.S.px(base) * t["size"]

    def _gap(self, a, b):
        """word gap between neighbouring tokens; tracked caps need a wider gap or "AND THREE" reads "ANDTHREE" """
        g = 0.27 * min(self._fs(a), self._fs(b))
        return g * 2.4 if "caps" in (a["role"], b["role"]) else g

    # ---------------- caption drawing
    def draw_caption(self, canvas, ci, o):
        cap = self.captions[ci]
        if o < cap["o0"] or o >= cap["o1"]:
            return
        fps = self.fps
        if cap.get("style") == "type":
            return self.draw_type(canvas, cap, o)
        lay = self.layout(ci, o)
        exit_q = 0.0
        if cap.get("exit") == "blur":
            exit_q = clamp((o - (cap["o1"] - 3 / fps)) / (3 / fps))
        for t in lay["toks"]:
            dt = (o - t["o"]) * fps
            if dt < 0:
                continue
            self.draw_token(canvas, t, dt, o, lay, exit_q)

    def draw_token(self, canvas, t, dt, o, lay, exit_q):
        role, sp, k, fps = t["role"], t["sp"], self.k, self.fps
        img = sp["img"]
        x, y = t["x"] - sp["ox"], t["y"] - sp["by"]
        alpha, blur, dy, scale = 1.0, 0.0, 0.0, 1.0
        if t.get("count") and role in ("emph", "big", "small"):
            img, sp = self.counter_sprite(t, dt, lay["scheme"])
            x, y = t["x"] - sp["ox"], t["y"] - sp["by"]
        if role == "emph":
            if self.S.emph_anim == "letters":
                p = clamp(dt / 8)
                img = self.letter_reveal(img, p)
                blur = 6 * (1 - expo_out(dt / 6)) * k
            else:
                e = expo_out(dt / 5)
                alpha, blur, scale = e, 18 * (1 - e) * k, 1.08 - 0.08 * e
        elif role in ("small", "big"):
            e = expo_out(dt / 3)
            alpha, blur, dy = e, 6 * (1 - e) * k, 10 * (1 - e) * k
        elif role == "caps":
            alpha = expo_out(dt / 3)
        elif role in ("box", "label"):
            # wipe left->right; later words extend the strip
            vis = [p for p, po in t["parts"] if o >= po]
            if len(vis) < len(t["parts"]):
                spv = self.token_sprite(role, " ".join(vis), lay["scheme"], t["size"])
                full_w = spv["adv"]
            else:
                full_w = sp["adv"]
            if len(t["parts"]) > 1 and len(vis) > 1:
                po = t["parts"][len(vis) - 1][1]
                prev_w = self.token_sprite(role, " ".join(vis[:-1]), lay["scheme"], t["size"])["adv"]
                e2 = expo_out((o - po) * fps / 2)
                full_w = prev_w + (full_w - prev_w) * e2
            e = expo_out(dt / 7)
            wv = max(4 * k, full_w * e)
            img = img.crop((0, 0, int(min(img.width, wv)), img.height))
        elif role == "pill":
            if dt < 3:  # the icon pops in 3 frames after the pill
                img = pill_sprite(t["text"], self.S.font("pill"), int(self.S.px("pill") * t["size"]), self.S.pill_bg,
                                  self.S.accent2, True, False)["img"]
            e = back_out(dt / 5, 1.2)
            shifted = Image.new("RGBA", img.size, (0, 0, 0, 0))
            shifted.paste(img, (0, int(round(40 * k * (1 - e)))))  # rises inside its own mask
            img = shifted
            alpha = clamp(dt / 2)
        if exit_q > 0:
            alpha *= 1 - ease_in(exit_q)
            blur += 14 * k * exit_q
            scale *= 1 - 0.05 * exit_q
        if blur > 0.5:
            img = sprite_blur(img, blur)
        if abs(scale - 1) > 0.002:
            w2, h2 = max(1, int(img.width * scale)), max(1, int(img.height * scale))
            cx, cy = x + img.width / 2, y + img.height / 2
            img = img.resize((w2, h2), Image.BILINEAR)
            x, y = cx - w2 / 2, cy - h2 / 2
        img = fade(img, alpha)
        comp(canvas, img, x, y + dy)
        if t.get("dots"):
            self.draw_dots(canvas, t, dt, lay)

    def letter_reveal(self, img, p):
        if p >= 1:
            return img
        arr = np.array(img)
        w = arr.shape[1]
        xs = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        soft = 0.35
        a = np.clip((p * (1 + soft) - xs) / soft, 0, 1)
        arr[..., 3] = (arr[..., 3].astype(np.float32) * a).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    def counter_sprite(self, t, dt, scheme):
        text = t["text"]
        m = re.search(r"[\d][\d,\.]*", text)
        if not m:
            return t["sp"]["img"], t["sp"]
        num_s = m.group(0).rstrip(".,")
        target = float(num_s.replace(",", ""))
        frames = float(t["count"]) * self.fps if isinstance(t["count"], (int, float)) and not isinstance(t["count"], bool) else 24
        e = expo_out(dt / max(1, frames))
        val = target * e
        dec = len(num_s.split(".")[1]) if "." in num_s else 0
        s = f"{val:,.{dec}f}" if "," in num_s else f"{val:.{dec}f}"
        new = text[:m.start()] + s + text[m.start() + len(num_s):]
        sp = self.token_sprite(t["role"], new, scheme, t["size"])
        # keep right edge stable by centring on the final width
        sp2 = dict(sp)
        sp2["ox"] = sp["ox"] - (t["sp"]["adv"] - sp["adv"]) / 2
        return sp["img"], sp2

    def draw_dots(self, canvas, t, dt, lay):
        k = self.k
        d = ImageDraw.Draw(canvas)
        r = 11 * k
        x = t["x"] + t["sp"]["adv"] + 22 * k
        y = t["y"] - r
        cols = [self.S.accent2, self.S.accent, self.S.extra]
        for i in range(3):
            if dt >= 4 + 3 * i:
                d.ellipse([x + i * 30 * k - r, y - r, x + i * 30 * k + r, y + r], fill=cols[i] + (255,))

    def draw_type(self, canvas, cap, o):
        """typewriter: text types along with the speech inside a solid box, cursor at the end"""
        S, k, W, fps = self.S, self.k, self.W, self.fps
        words = cap["words"]
        n_chars = 0
        full = " ".join(str(w["w"]) for w in words)
        idx = 0
        for i, w in enumerate(words):
            txt = str(w["w"])
            start = w["o"]
            end = words[i + 1]["o"] if i + 1 < len(words) else start + 0.06 * len(txt)
            dur = max(1 / fps, min(end - start, 0.07 * len(txt)))
            frac = clamp((o - start) / dur)
            if o >= start:
                n_chars = idx + int(round(len(txt) * frac))
            idx += len(txt) + 1
        shown = full[:n_chars]
        scheme, shot = self.scheme_at(o)
        f = get_font(S.font("type"), int(S.px("type") * float(shot.get("text_scale", 1.2 if shot["kind"] == "design" else 1.0))))
        maxw = W * 0.74
        lines, cur = [], ""
        for word in shown.split(" "):
            test = (cur + " " + word).strip() if cur else word
            if f.getlength(test) > maxw and cur:
                lines.append(cur)
                cur = word
            else:
                cur = test
        lines.append(cur)
        lines[-1] += "|"
        asc, desc = f.getmetrics()
        lh = int((asc + desc) * 1.12)
        padx, pady = 20 * k, 14 * k
        bw = max(f.getlength(l) for l in lines) + 2 * padx
        bh = lh * len(lines) + 2 * pady
        x0 = cap.get("x", 0.11) * W if cap.get("align", "left") == "left" else (W - bw) / 2
        y0 = cap.get("pos", 0.6) * self.H - bh / 2
        layer = Image.new("RGBA", (int(bw) + 2, int(bh) + 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.rectangle([0, 0, bw, bh], fill=S.type_bg + (255,))
        for i, l in enumerate(lines):
            d.text((padx, pady + i * lh + asc), l, font=f, fill=(255, 255, 255, 255), anchor="ls")
        alpha = clamp((o - cap["o0"]) * fps / 3)
        comp(canvas, fade(layer, alpha), x0, y0)

    # ---------------- name tag / header / ghost
    def draw_nametag(self, canvas, base, o):
        nt = self.nametag
        if not nt or o < nt["o0"] or o >= nt["o1"]:
            return
        S, k, W, H, fps = self.S, self.k, self.W, self.H, self.fps
        dt = (o - nt["o0"]) * fps
        style = nt.get("style", S.name_style)
        out_q = clamp((o - (nt["o1"] - 4 / fps)) * fps / 4) if not nt.get("hard_out", True) else 0.0
        if style == "header":
            return self.draw_header(canvas, o, {"left": [nt["name"], nt.get("title", "")], "right": nt.get("right")}, dt)
        if style == "title":
            sp = text_sprite(nt["name"], S.font("nametitle"), int(150 * k), S.ink if nt.get("dark", True) else S.white)
            st = text_sprite(nt.get("title", ""), S.font("small"), int(34 * k), S.ink if nt.get("dark", True) else S.white)
            e = expo_out(dt / 6)
            x = W * 0.07
            y = H * float(nt.get("y", 0.2))
            comp(canvas, fade(sprite_blur(sp["img"], 10 * k * (1 - e)), e), x - sp["ox"] - 30 * k * (1 - e), y - sp["by"])
            if dt >= 5:
                comp(canvas, fade(st["img"], expo_out((dt - 5) / 4)), x - st["ox"] + 6 * k, y + 50 * k - st["by"])
            return
        dark_text = style == "light"
        name_col = (40, 40, 44) if dark_text else (255, 255, 255)
        sn = text_sprite(nt["name"], S.font("name"), int(42 * k), name_col)
        title_col = (90, 90, 96) if dark_text else (235, 235, 235)
        st = text_sprite(nt.get("title", ""), S.font("title"), int(27 * k), title_col) if nt.get("title") else None
        padx, pady = 22 * k, 14 * k
        inner_w = max(sn["adv"], st["adv"] if (st and style != "solid") else 0)
        bw = inner_w + 2 * padx
        name_h = sn["bottom"] - sn["top"]
        title_h = (st["bottom"] - st["top"]) if st else 0
        bh = name_h + 2 * pady + ((title_h + 8 * k) if (st and style != "solid") else 0)
        x0, y0 = W * float(nt.get("x", 0.045)), H * float(nt.get("y", 0.715))
        e = expo_out(dt / 4)
        bx = x0 - (1 - e) * (x0 + bw)
        a_out = 1 - out_q
        box = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
        d = ImageDraw.Draw(box)
        r = int(10 * k)
        if style == "glass":
            region = base.crop((int(max(0, bx)), int(y0), int(max(0, bx) + bw), int(y0 + bh))).filter(ImageFilter.GaussianBlur(18 * k))
            glass = Image.new("RGBA", box.size, (0, 0, 0, 0))
            glass.paste(region.convert("RGBA"), (0, 0))
            m = Image.new("L", box.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=r, fill=255)
            box.paste(glass, (0, 0), m)
            d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=r, fill=(255, 255, 255, 40), outline=(255, 255, 255, 110), width=max(1, int(1.5 * k)))
        elif style == "light":
            d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=r, fill=(255, 255, 255, 205))
        else:  # solid
            d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(4 * k), fill=(255, 255, 255, 255))
            sn = text_sprite(nt["name"], S.font("name"), int(42 * k), (20, 20, 20))
        boxi = sprite_blur(box, 10 * k * (1 - e))
        comp(canvas, fade(boxi, a_out), bx, y0)
        # text
        words = nt["name"].split()
        if dt >= 5:
            shown = " ".join(words[:min(len(words), 1 + int((dt - 5) // 2))])
            col = (20, 20, 20) if style == "solid" else name_col
            s2 = text_sprite(shown, S.font("name"), int(42 * k), col)
            comp(canvas, fade(s2["img"], a_out * expo_out((dt - 5) / 3)), bx + padx - s2["ox"], y0 + pady - sn["top"] - s2["by"])
        if st and dt >= 7:
            ty = (y0 + pady + name_h + 8 * k - st["top"]) if style != "solid" else (y0 + bh + 10 * k - st["top"])
            stc = st if style != "solid" else text_sprite(nt.get("title", ""), S.font("title"), int(27 * k), (240, 240, 240))
            comp(canvas, fade(stc["img"], a_out * expo_out((dt - 7) / 4)), bx + padx - stc["ox"] - (padx if style == "solid" else 0) + (2 * k if style == "solid" else 0), ty - stc["by"])

    def draw_header(self, canvas, o, hd=None, dt=None):
        hd = hd or self.header
        if not hd:
            return
        S, k, W, H = self.S, self.k, self.W, self.H
        scheme, _ = self.scheme_at(o)
        col = S.white if scheme == "video" else S.ink
        sub = (225, 225, 225) if scheme == "video" else S.muted
        a = 1.0 if dt is None else expo_out(dt / 6)
        if hd.get("style") == "titlecard":
            kick = text_sprite(f"— {hd.get('kicker', '')} —", S.font("small"), int(30 * k), S.accent)
            tt = text_sprite(hd.get("title", ""), S.font("emph"), int(62 * k), S.accent)
            bw = max(kick["adv"], tt["adv"]) + 70 * k
            bh = 150 * k
            x0, y0 = (W - bw) / 2, H * 0.085
            box = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
            ImageDraw.Draw(box).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(22 * k), fill=S.accent2 + (240,))
            comp(canvas, fade(box, a), x0, y0)
            comp(canvas, fade(kick["img"], a), (W - kick["adv"]) / 2 - kick["ox"], y0 + 48 * k - kick["by"])
            comp(canvas, fade(tt["img"], a), (W - tt["adv"]) / 2 - tt["ox"], y0 + 118 * k - tt["by"])
            return
        y = H * 0.045
        left = [l for l in hd.get("left", []) if l]
        for i, line in enumerate(left):
            sp = text_sprite(line.upper(), S.font("medium" if i == 0 else "regular"), int((25 if i == 0 else 21) * k), col if i == 0 else sub, 0.12)
            comp(canvas, fade(sp["img"], a), W * 0.045 - sp["ox"], y + i * 32 * k - sp["by"] + 24 * k)
        brand = self.plan.get("brand", "")
        right = [r for r in (hd.get("right") or (["EDITED BY", brand] if brand else [])) if r]
        for i, line in enumerate(right):
            sp = text_sprite(line.upper(), S.font("medium" if i == 1 else "regular"), int((21 if i == 0 else 25) * k), sub if i == 0 else col, 0.12)
            comp(canvas, fade(sp["img"], a), W * 0.955 - sp["adv"] - sp["ox"], y + i * 32 * k - sp["by"] + 24 * k)
        if hd.get("swatches", True) and right:
            d = ImageDraw.Draw(canvas)
            for i, cc in enumerate([S.accent2, S.pill_bg, (255, 255, 255)]):
                xx = W * 0.955 - (3 - i) * 22 * k
                yy = y + len(right) * 32 * k + 18 * k
                d.rectangle([xx, yy, xx + 15 * k, yy + 15 * k], fill=cc + (int(255 * a),))

    def draw_ghost(self, canvas, o):
        k, W, H = self.k, self.W, self.H
        for g in self.ghosts:
            if not (g["o0"] <= o < g["o1"]):
                continue
            key = ("ghost", g["text"])
            if key not in self._layer_cache:
                sp = text_sprite(g["text"], self.S.font("ghost"), int(g.get("size", 360) * k), (255, 255, 255))
                self._layer_cache[key] = (fade(sprite_blur(sp["img"], 9 * k), float(g.get("opacity", 0.14))), sp)
            img, sp = self._layer_cache[key]
            x = W * 0.04 - float(g.get("speed", 70)) * k * (o - g["o0"]) - sp["ox"]
            a = clamp((o - g["o0"]) * self.fps / 8) * clamp((g["o1"] - o) * self.fps / 8)
            comp(canvas, fade(img, a), x, H * float(g.get("y", 0.985)) - sp["by"])

    # ---------------- shot bases
    def aroll_base(self, s, o, f):
        W, H, k = self.W, self.H, self.k
        arr = self.readers.get(self.spine_v, W, H).frame(o)
        z = s.get("zoom", 1.0)
        z0, z1 = (z if isinstance(z, (list, tuple)) else (z, z))
        p = clamp((o - s["o0"]) / max(1e-6, s["o1"] - s["o0"]))
        zz = z0 + (z1 - z0) * p
        zz *= self.punch_mult(s, f)
        img = Image.fromarray(arr)
        if zz > 1.001:
            img = zoom_crop(img, zz, s.get("focus_x", 0.5), s.get("focus_y", 0.42))
        hk = self.hook
        darken = 0.0
        if hk and hk["o0"] <= o < hk["o1"]:
            img = fast_blur(img, float(hk.get("blur", 5)) * k)
            darken = float(hk.get("darken", 0.2))
        return self.apply_grad(img, s.get("gradient", 1.0), darken)

    def apply_grad(self, img, strength=1.0, darken=0.0):
        arr = np.asarray(img).astype(np.float32) if darken > 0 else np.array(img)
        if darken > 0:
            arr *= (1 - darken)
            y0 = self.grad_y0
            arr[y0:] *= (1 - (1 - self.grad_mult[y0:]) * strength)
            return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        if strength > 0:
            y0 = self.grad_y0
            seg = arr[y0:].astype(np.float32) * (1 - (1 - self.grad_mult[y0:]) * strength)
            arr[y0:] = seg.astype(np.uint8)
        return Image.fromarray(arr)

    def punch_mult(self, s, f):
        if "punch" in s.get("_parts", ()):
            dt = f - s["f0"]
            return 1 + 0.12 * (1 - expo_out(dt / 6))
        return 1.0

    def broll_base(self, s, o, f):
        W, H = self.W, self.H
        src = self.m(s["src"])
        t_media = float(s.get("in", 0.0)) + (o - s["o0"])
        arr = self.readers.get(src, W, H, s.get("focus_x", 0.5), s.get("focus_y", 0.5), s.get("loop", False)).frame(t_media)
        img = Image.fromarray(arr)
        z = s.get("zoom", [1.0, 1.06])
        z0, z1 = (z if isinstance(z, (list, tuple)) else (z, z))
        p = (o - s["o0"]) / max(1e-6, s["o1"] - s["o0"])
        zz = (z0 + (z1 - z0) * p) * self.punch_mult(s, f)
        if zz > 1.001:
            img = zoom_crop(img, zz, 0.5, 0.5)
        img = treat(img, s.get("treat", "none"), self, f)
        return self.apply_grad(img, s.get("gradient", 0.9))

    def bg_image(self, bg, f):
        W, H, S = self.W, self.H, self.S
        key = bg
        if key not in self._bg_cache:
            if bg == "paper":
                im = radial(W, H, S.paper, shade(S.paper, 0.9), 0.95)
            elif bg == "grey":
                im = radial(W, H, (244, 244, 244), (186, 186, 188), 0.85)
            elif bg == "black":
                im = radial(W, H, (22, 22, 24), (6, 6, 7), 0.9)
            elif bg == "blush":
                im = vgrad(W, H, S.paper, S.extra)
            elif bg == "sky":
                im = vgrad(W, H, (54, 108, 176), (176, 206, 232))
            elif bg == "blueprint":
                im = Image.new("RGB", (W, H), (40, 84, 160))
                d = ImageDraw.Draw(im)
                step = int(54 * self.k)
                for x in range(0, W, step):
                    d.line([(x, 0), (x, H)], fill=(78, 118, 186), width=1)
                for y in range(0, H, step):
                    d.line([(0, y), (W, y)], fill=(78, 118, 186), width=1)
            elif bg == "accent":
                im = vgrad(W, H, shade(S.accent2, 1.1), shade(S.accent2, 0.75))
            elif str(bg).startswith("image:"):
                im = Image.fromarray(self.readers.get(self.m(bg.split(":", 1)[1]), W, H).frame(0))
            else:
                im = Image.new("RGB", (W, H), hexrgb(bg) if str(bg).startswith("#") else S.paper)
            self._bg_cache[key] = im
        return self._bg_cache[key]

    def design_base(self, s, o, f):
        W, H, k = self.W, self.H, self.k
        bg = s.get("bg", "paper")
        canvas = self.bg_image(bg, f).convert("RGBA")
        t_rel = o - s["o0"]
        dtf = (f - s["f0"])
        for d in s.get("decor", []):
            self.draw_decor(canvas, d, s, t_rel)
        media = s.get("media")
        if media:
            items = media if isinstance(media, list) else [media]
            for mi, md in enumerate(items):
                self.draw_media(canvas, md, s, o, dtf - int(md.get("delay", 0) * self.fps))
        for lb in s.get("labels", []):
            self.draw_label(canvas, lb, s, t_rel)
        img = canvas.convert("RGB")
        push = float(s.get("push", 0.05))
        p = t_rel / max(1e-6, s["o1"] - s["o0"])
        zz = (1 + push * p) * self.punch_mult(s, f)
        if zz > 1.001:
            img = zoom_crop(img, zz, 0.5, 0.5)
        if s.get("grain", bg in ("paper", "sky", "blush", "grey", "blueprint")):
            img = add_grain(img, self.noise[f % 3], 7.0)
        return img

    def draw_decor(self, canvas, d, s, t):
        W, H, k, S = self.W, self.H, self.k, self.S
        name = d if isinstance(d, str) else d.get("type")
        if name == "circles":
            layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(layer)
            rnd = random.Random(int(s["o0"] * 100))
            for i in range(6):
                side = i % 2
                cx = (rnd.uniform(-0.05, 0.16) if side == 0 else rnd.uniform(0.84, 1.05)) * W
                cy = rnd.uniform(0.08, 0.92) * H
                r = rnd.uniform(40, 120) * k
                cx += math.sin(t * 1.3 + i) * 14 * k
                cy += math.cos(t * 1.1 + i * 2) * 18 * k
                dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=S.extra + (150,))
            canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2 * k)))
        elif name == "sparkles":
            dr = ImageDraw.Draw(canvas)
            rnd = random.Random(int(s["o0"] * 100) + 3)
            for i in range(3):
                cx, cy = rnd.uniform(0.1, 0.9) * W, rnd.uniform(0.1, 0.5) * H
                r = (26 + 8 * math.sin(t * 4 + i)) * k
                dr.polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
                            (cx, cy + r), (cx - r * 0.22, cy + r * 0.22), (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], fill=S.accent2 + (255,))
        elif name == "watermark":
            txt = (d.get("text") if isinstance(d, dict) else None) or self.plan.get("brand") or ""
            if txt:
                sp = text_sprite(txt.upper(), S.font("medium"), int(20 * k), S.muted, 0.5)
                comp(canvas, sp["img"], (W - sp["adv"]) / 2 - sp["ox"], H * 0.04 - sp["by"] + 20 * k)
        elif name == "brackets":
            box = self.media_box(s.get("media") if isinstance(s.get("media"), dict) else {}, "rounded")
            x0, y0, bw, bh = box
            pad, L, wdt = 24 * k, 60 * k, max(2, int(5 * k))
            dr = ImageDraw.Draw(canvas)
            for (cx, cy, sx, sy) in [(x0 - pad, y0 - pad, 1, 1), (x0 + bw + pad, y0 - pad, -1, 1),
                                     (x0 - pad, y0 + bh + pad, 1, -1), (x0 + bw + pad, y0 + bh + pad, -1, -1)]:
                dr.line([(cx, cy), (cx + sx * L, cy)], fill=S.accent2 + (255,), width=wdt)
                dr.line([(cx, cy), (cx, cy + sy * L)], fill=S.accent2 + (255,), width=wdt)

    def media_box(self, md, style):
        W, H = self.W, self.H
        defaults = {"rounded": [0.09, 0.40, 0.82, 0.40], "longshadow": [0.08, 0.40, 0.76, 0.38], "window": [0.08, 0.38, 0.84, 0.40],
                    "tilt": [0.1, 0.40, 0.8, 0.38], "polaroid": [0.16, 0.36, 0.68, 0.40], "porthole": [0.08, 0.30, 0.84, 0.0],
                    "letterbox": [0.0, 0.40, 1.0, 0.0], "plain": [0.1, 0.4, 0.8, 0.4], "photo": [0.1, 0.3, 0.8, 0.4]}
        b = md.get("box") or defaults.get(style, defaults["rounded"])
        x, y, w, h = b[0] * W, b[1] * H, b[2] * W, b[3] * H
        if style == "porthole":
            h = w
        if style == "letterbox" and b[3] == 0:
            h = W / float(md.get("aspect", 2.35))
            y = b[1] * H - h / 2 if b[1] > 0 else (H - h) / 2
        return x, y, w, h

    def draw_media(self, canvas, md, s, o, dtf):
        if dtf < 0:
            return
        W, H, k, S = self.W, self.H, self.k, self.S
        style = md.get("style", "rounded")
        x, y, bw, bh = self.media_box(md, style)
        src = self.m(md["src"])
        t_media = float(md.get("in", 0.0)) + (o - s["o0"]) - float(md.get("delay", 0))
        ih = bh - (46 * k if style == "window" else 0)
        arr = self.readers.get(src, int(bw), int(ih), md.get("focus_x", 0.5), md.get("focus_y", 0.5), md.get("loop", False)).frame(t_media)
        im = Image.fromarray(arr)
        if md.get("treat"):
            im = treat(im, md["treat"], self, int(o * self.fps))
        anim = md.get("anim", "rise")
        e = expo_out(dtf / 9) if anim != "none" else 1.0
        dy = (1 - e) * 70 * k if anim == "rise" else 0.0
        if anim in ("left", "right"):  # slides in from that side
            x += (1 - e) * 180 * k * (-1 if anim == "left" else 1)
        a = e
        layer_key = ("mediaframe", style, int(bw), int(bh), int(x), int(y))
        if style == "longshadow" and layer_key not in self._layer_cache:
            sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(sh)
            L = int(220 * k)
            for i in range(L, 0, -2):
                al = int(235 * (1 - i / L) ** 1.6)
                dr.rounded_rectangle([x + i, y + i, x + bw + i, y + bh + i], radius=int(26 * k), fill=S.accent2 + (al,))
            self._layer_cache[layer_key] = sh
        if style in ("rounded", "window", "polaroid", "tilt", "porthole") and ("shadow",) + layer_key not in self._layer_cache:
            sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(sh)
            if style == "porthole":
                dr.ellipse([x, y + 18 * k, x + bw, y + bh + 18 * k], fill=(0, 0, 0, 90))
            else:
                ex = 22 * k if style == "polaroid" else 0
                dr.rounded_rectangle([x - ex, y + 20 * k - ex, x + bw + ex, y + bh + 20 * k + ex * 4], radius=int(28 * k), fill=(0, 0, 0, 70))
            self._layer_cache[("shadow",) + layer_key] = sh.filter(ImageFilter.GaussianBlur(26 * k))
        card = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
        if style == "window":
            d = ImageDraw.Draw(card)
            d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=int(16 * k), fill=(236, 236, 239, 255))
            for i, cc in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
                cx = 26 * k + i * 26 * k
                d.ellipse([cx - 8 * k, 23 * k - 8 * k, cx + 8 * k, 23 * k + 8 * k], fill=cc + (255,))
            m = rounded_mask(int(bw), int(ih), int(16 * k), top=False)
            card.paste(im.convert("RGBA"), (0, int(46 * k)), m)
        elif style == "porthole":
            m = Image.new("L", (int(bw), int(bh)), 0)
            ImageDraw.Draw(m).ellipse([0, 0, bw - 1, bh - 1], fill=255)
            card.paste(im.convert("RGBA"), (0, 0), m)
            ImageDraw.Draw(card).ellipse([2, 2, bw - 3, bh - 3], outline=(255, 255, 255, 220), width=max(2, int(4 * k)))
        elif style == "letterbox":
            card.paste(im.convert("RGBA"), (0, 0))
        elif style in ("polaroid", "photo"):
            pass
        else:
            m = rounded_mask(int(bw), int(bh), int(26 * k))
            card.paste(im.convert("RGBA"), (0, 0), m)
        if style == "polaroid":
            fr = int(22 * k)
            card = Image.new("RGBA", (int(bw) + 2 * fr, int(bh) + fr + int(90 * k)), (250, 249, 246, 255))
            card.paste(im.convert("RGBA"), (fr, fr))
            x, y = x - fr, y - fr
        if style == "photo":  # collage print: square corners, optional paper border, rotation, soft drop shadow
            bd = int(float(md.get("border", 0)) * k)
            card = Image.new("RGBA", (int(bw) + 2 * bd, int(bh) + 2 * bd), tuple(md.get("border_color", (236, 232, 222))) + (255,))
            card.paste(im.convert("RGBA"), (bd, bd))
            x, y = x - bd, y - bd
            rot = float(md.get("rot", 0))
            if abs(rot) > 0.01:
                cw, ch = card.size
                card = card.rotate(rot, resample=Image.BICUBIC, expand=True)
                x, y = x - (card.width - cw) / 2, y - (card.height - ch) / 2
            skey = ("photoshadow", int(bw), int(bh), bd, round(rot, 2))
            if skey not in self._layer_cache:
                pad = int(40 * k)
                sm = Image.new("RGBA", (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
                sm.paste(Image.new("RGBA", card.size, (0, 0, 0, 170)), (pad, pad), card.getchannel("A"))
                self._layer_cache[skey] = (sm.filter(ImageFilter.GaussianBlur(18 * k)), pad)
            psh, pad = self._layer_cache[skey]
            comp(canvas, fade(psh, a), x - pad + 10 * k, y - pad + 16 * k + dy)
        if style == "tilt":
            card = perspective(card, float(md.get("tilt", 0.09)))
        sh = self._layer_cache.get(layer_key) if style == "longshadow" else self._layer_cache.get(("shadow",) + layer_key)
        if sh is not None:
            comp(canvas, fade(sh, a) if a < 1 else sh, 0, dy)
        comp(canvas, fade(card, a), x, y + dy)

    def draw_label(self, canvas, lb, s, t_rel):
        S, k, W, H = self.S, self.k, self.W, self.H
        if t_rel < float(lb.get("in", 0)):
            return
        scheme = "video" if s.get("bg") in ("black", "sky", "blueprint") else "paper"
        colkey = lb.get("color", "ink")
        col = {"ink": S.ink if scheme == "paper" else S.white, "muted": S.muted, "accent": S.accent2 if scheme == "paper" else S.accent,
               "white": (255, 255, 255)}.get(colkey, hexrgb(colkey) if str(colkey).startswith("#") else S.ink)
        text = lb["text"].upper() if lb.get("caps") else lb["text"]
        role = lb.get("font", "regular")
        fpath = S.font(role) if role in S.fonts else resolve_font(role)
        sp = text_sprite(text, fpath, int(lb.get("size", 30) * k), col, float(lb.get("tracking", 0)))
        x = lb.get("x", 0.5) * W
        al = lb.get("align", "center")
        x = x - sp["adv"] / 2 if al == "center" else x - sp["adv"] if al == "right" else x
        a = expo_out((t_rel - float(lb.get("in", 0))) * self.fps / 5)
        comp(canvas, fade(sp["img"], a), x - sp["ox"], lb.get("y", 0.1) * H - sp["by"])

    # ---------------- transitions (post, on the composited frame)
    def post(self, img, f):
        k = self.k
        for f0, kind, si in self.trans:
            d = f - f0
            if kind == "flash" and 0 <= d <= 4:
                a = [0.88, 0.55, 0.3, 0.14, 0.05][d]
                img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), a)
            elif kind == "leak" and -3 <= d <= 8:
                a = smooth((d + 3) / 4) if d < 1 else 1 - smooth((d - 1) / 7)
                img = light_leak(img, a, d, self)
            elif kind == "defocus" and 0 <= d < 9:
                img = fast_blur(img, 22 * k * (1 - expo_out(d / 9)))
            elif kind == "whip" and -2 <= d <= 3:
                s = 1 - abs(d - 0.5) / 3.5
                img = hblur(img, int(1 + 26 * s))
            elif kind == "glitch" and d in (0, 2):
                img = glitch(img, k, seed=f)
        return img

    # ---------------- motion transitions (two shots composited; text is drawn on top and never moves)
    def shot_base(self, s, f):
        o = f / self.fps
        kind = s.get("kind", "aroll")
        if kind == "broll":
            return self.broll_base(s, o, f)
        if kind == "design":
            return self.design_base(s, o, f)
        return self.aroll_base(s, o, f)

    def motion_at(self, f):
        for m in self.motions:
            if m["w0"] <= f < m["w1"]:
                return m
        return None

    def morph_mask(self, e):
        """superellipse mask centred on the frame: a circle that grows, squares off and stretches to the frame"""
        if e <= 0.002:
            return None
        W, H = self.W, self.H
        if e >= 0.999:
            return np.ones((H, W), np.float32)
        key = ("mgrid", W, H)
        if key not in self._layer_cache:
            ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
            self._layer_cache[key] = (np.abs(xs - W / 2), np.abs(ys - H / 2))
        dx, dy = self._layer_cache[key]
        t = smooth((e - 0.25) / 0.75)
        r0 = W * 0.5
        a = max(1.0, e * (r0 + t * (W * 0.54 - r0)))
        b = max(1.0, e * (r0 + t * (H * 0.54 - r0)))
        n = 2.0 + 10.0 * e ** 1.5
        with np.errstate(over="ignore", invalid="ignore"):
            r = ((dx / a) ** n + (dy / b) ** n) ** (1.0 / n)
            return np.nan_to_num(np.clip((1 - r) * min(a, b) / 1.5, 0, 1), nan=0.0).astype(np.float32)

    @staticmethod
    def motion_p(m, f):
        return (f - m["w0"] + 0.5) / max(1, m["w1"] - m["w0"])

    def slide_geom(self, m, f):
        """(horizontal?, sign, travel size in px, current offset in px) for a slide motion"""
        kind = m["kind"]
        d = kind.split("-", 1)[1] if "-" in kind else "left"
        horiz = d in ("left", "right")
        size = self.W if horiz else self.H
        sign = 1 if d in ("left", "up") else -1
        return horiz, sign, size, int(round(expo_in_out(self.motion_p(m, f)) * size))

    def morph_eases(self, m, f):
        """(accent shape ease, incoming shot ease); the incoming shot trails the accent shape"""
        p = self.motion_p(m, f)
        return cubic_in_out(p * 1.12), cubic_in_out((p - 0.16) / 0.84)

    def draw_captions(self, canvas, f, o):
        """Captions travel with their picture: during a slide they ride on their own shot, and during a morph
        the incoming captions are revealed inside the growing shape while the outgoing ones are covered by it.
        A caption that spans the cut, or any caption during a zoom, stays put (landed text never moves)."""
        live = [ci for ci, c in enumerate(self.captions) if c["o0"] <= o < c["o1"]]
        m = self.motion_at(f)
        if m is None or not (m["kind"].startswith("slide") or m["kind"] == "morph"):
            for ci in live:
                self.draw_caption(canvas, ci, o)
            return
        fps, c_o = self.fps, m["c"] / self.fps
        layers = {}
        for ci in live:
            cap = self.captions[ci]
            side = "b" if cap["o0"] >= c_o - 4 / fps else ("a" if cap["o1"] <= c_o + 2 / fps else None)
            if side is None:
                self.draw_caption(canvas, ci, o)
                continue
            if side not in layers:
                layers[side] = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            self.draw_caption(layers[side], ci, o)
        if m["kind"].startswith("slide"):
            horiz, sign, size, off = self.slide_geom(m, f)
            shifts = {"a": -sign * off, "b": sign * (size - off)}
            for side, lay in layers.items():
                moved = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
                moved.paste(lay, (shifts[side], 0) if horiz else (0, shifts[side]))
                canvas.alpha_composite(moved)
            return
        ea, eb = self.morph_eases(m, f)
        for side, lay in layers.items():
            mask = self.morph_mask(ea if side == "a" else eb)
            if side == "b" and mask is None:
                continue  # the incoming shot has not opened yet
            if mask is not None:
                arr = np.array(lay)
                keep = (1 - mask) if side == "a" else mask
                arr[..., 3] = (arr[..., 3].astype(np.float32) * keep).astype(np.uint8)
                lay = Image.fromarray(arr, "RGBA")
            canvas.alpha_composite(lay)

    def base_at(self, f):
        m = self.motion_at(f)
        if m is None:
            return self.shot_base(self.shot_at(f), f)
        A, B = self.shots[m["a"]], self.shots[m["b"]]

        def held(s, ff):  # A-roll keeps playing (the spine is continuous); other shots hold their edge frame
            return ff if s.get("kind", "aroll") == "aroll" else min(max(ff, s["f0"]), s["f1"] - 1)

        fa, fb = held(A, f), held(B, f)
        kind, c, w0, w1 = m["kind"], m["c"], m["w0"], m["w1"]
        W, H = self.W, self.H
        if kind.startswith("zoom"):
            soft = kind == "zoom-soft"
            zin, zout, blur = (0.10, 0.93, 0.05) if soft else (0.45, 0.78, 0.20)
            if f < c:  # outgoing zooms in, accelerating into the cut
                q = expo_in((f - w0 + 1) / max(1, c - w0))
                return zoom_blur(self.shot_base(A, fa), 1 + zin * q, blur * q)
            q = expo_out((f - c) / max(1, w1 - c))  # incoming keeps zooming in and settles at 100 %
            return zoom_blur(self.shot_base(B, fb), zout + (1 - zout) * q, blur * (1 - q))
        p = (f - w0 + 0.5) / max(1, w1 - w0)
        ia, ib = self.shot_base(A, fa), self.shot_base(B, fb)
        if kind.startswith("slide"):
            horiz, sign, size, off = self.slide_geom(m, f)
            out = Image.new("RGB", (W, H))
            if horiz:
                out.paste(ia, (-sign * off, 0))
                out.paste(ib, (sign * (size - off), 0))
            else:
                out.paste(ia, (0, -sign * off))
                out.paste(ib, (0, sign * (size - off)))
            half = 0.5 / max(1, w1 - w0)
            travel = abs(expo_in_out(p + half) - expo_in_out(p - half)) * size  # px moved this frame
            n = int(clamp(1 + travel * 0.45, 1, size / 6))
            return hblur(out, n) if horiz else vblur(out, n)
        # morph: an accent shape grows from the centre and morphs circle -> squircle -> full frame;
        # the incoming shot follows inside it, the outgoing shot eases forward behind it
        ea, eb = self.morph_eases(m, f)
        out = np.asarray(scale_any(ia, 1 + 0.06 * cubic_in_out(p)), np.float32)
        ma = self.morph_mask(ea)
        if ma is not None:
            out = out * (1 - ma[..., None]) + np.array(self.S.accent2, np.float32) * ma[..., None]
        mb = self.morph_mask(eb)
        if mb is not None:
            out = out * (1 - mb[..., None]) + np.asarray(ib, np.float32) * mb[..., None]
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

    # ---------------- frame
    def frame(self, f):
        o = f / self.fps
        s = self.shot_at(f)
        kind = s.get("kind", "aroll")
        base = self.base_at(f)
        canvas = base.convert("RGBA")
        if kind in ("aroll", "broll"):
            self.draw_ghost(canvas, o)
        if self.header and self.header.get("style") == "titlecard":
            self.draw_header(canvas, o)
        self.draw_captions(canvas, f, o)
        self.draw_nametag(canvas, base, o)
        if self.header and self.header.get("style") != "titlecard":
            self.draw_header(canvas, o)
        return self.post(canvas.convert("RGB"), f)

# ----------------------------------------------------------------------------- image ops


def zoom_crop(img, z, fx=0.5, fy=0.5):
    W, H = img.size
    cw, ch = W / z, H / z
    x0 = clamp(fx * W - cw / 2, 0, W - cw)
    y0 = clamp(fy * H - ch / 2, 0, H - ch)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def shade(c, f):
    return tuple(int(clamp(v * f, 0, 255)) for v in c)


def radial(W, H, inner, outer, reach=0.9):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xs - W / 2) / (W / 2)) ** 2 + ((ys - H * 0.45) / (H / 2)) ** 2) / reach
    t = np.clip(d, 0, 1)[..., None] ** 1.6
    a, b = np.array(inner, np.float32), np.array(outer, np.float32)
    return Image.fromarray((a * (1 - t) + b * t).astype(np.uint8))


def vgrad(W, H, top, bottom):
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a, b = np.array(top, np.float32), np.array(bottom, np.float32)
    arr = np.broadcast_to(a * (1 - t) + b * t, (H, W, 3))
    return Image.fromarray(arr.astype(np.uint8))


def rounded_mask(w, h, r, top=True):
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    if not top:
        d.rectangle([0, 0, w - 1, r], fill=255)
    return m


def add_grain(img, noise, amount):
    arr = np.asarray(img).astype(np.float32)
    arr += noise[..., None] * amount
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def treat(img, spec, R, f):
    parts = str(spec or "none").split("+")
    if "bw" in parts:
        g = img.convert("L")
        arr = np.asarray(g).astype(np.float32)
        arr = np.clip((arr - 128) * 1.18 + 128, 0, 255)
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGB")
    if "desat" in parts:
        g = img.convert("L").convert("RGB")
        img = Image.blend(img, g, 0.6)
    if "dim" in parts:
        img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), 0.28)
    if "grain" in parts:
        n = R.noise[f % 3]
        if n.shape[:2] != (img.height, img.width):
            n = np.resize(n, (img.height, img.width))
        img = add_grain(img, n, 12.0)
    return img


def perspective(card, tilt):
    w, h = card.size
    dx = w * tilt
    # output quad (top narrower) -> input rect
    dst = [(dx, 0), (w - dx, 0), (w, h), (0, h)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    coeffs = np.linalg.solve(np.array(A, np.float64), np.array(B, np.float64))
    return card.transform((w, h), Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC)


def hblur(img, n):
    if n <= 1:
        return img
    w, h = img.size
    return img.resize((max(1, w // n), h), Image.BILINEAR).resize((w, h), Image.BILINEAR)


def vblur(img, n):
    if n <= 1:
        return img
    w, h = img.size
    return img.resize((w, max(1, h // n)), Image.BILINEAR).resize((w, h), Image.BILINEAR)


def scale_any(img, z, fx=0.5, fy=0.5):
    """scale about the centre; z < 1 fills the border with a mirror of the frame (hidden by motion blur)"""
    if abs(z - 1) < 1e-3:
        return img
    if z > 1:
        return zoom_crop(img, z, fx, fy)
    W, H = img.size
    px = min(W - 1, int(math.ceil(W * (1 / z - 1) / 2)) + 2)
    py = min(H - 1, int(math.ceil(H * (1 / z - 1) / 2)) + 2)
    big = Image.fromarray(np.pad(np.asarray(img), ((py, py), (px, px), (0, 0)), mode="reflect"))
    bw, bh = W / z, H / z
    x0, y0 = px + W / 2 - bw / 2, py + H / 2 - bh / 2
    return big.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh))


def zoom_blur(img, z, amt, n=4):
    """radial zoom blur: average of n copies scaled from z to z*(1+amt)"""
    if amt < 0.004:
        return scale_any(img, z)
    acc = None
    for i in range(n):
        layer = np.asarray(scale_any(img, z * (1 + amt * i / (n - 1))), np.float32)
        acc = layer if acc is None else acc + layer
    return Image.fromarray((acc / n).astype(np.uint8))


def glitch(img, k, seed=0):
    arr = np.array(img)
    out = arr.copy()
    sh = int(14 * k)
    out[..., 0] = np.roll(arr[..., 0], sh, axis=1)
    out[..., 2] = np.roll(arr[..., 2], -sh, axis=1)
    rnd = random.Random(seed)
    H = arr.shape[0]
    for _ in range(6):
        y0 = rnd.randint(0, H - 40)
        hh = rnd.randint(int(20 * k), int(120 * k))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], rnd.randint(-int(80 * k), int(80 * k)), axis=1)
    return Image.fromarray(out)


def light_leak(img, a, d, R):
    W, H = img.size
    key = ("leak", W, H)
    if key not in R._layer_cache:
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        layers = []
        for cx in (0.25, 0.5, 0.75):
            dist = np.sqrt(((xs - cx * W) / (1.1 * W)) ** 2 + ((ys - 0.4 * H) / (0.8 * H)) ** 2)
            m = np.clip(1 - dist, 0, 1) ** 0.9
            col = np.array([255, 240, 214], np.float32)
            layers.append((m[..., None] * col).astype(np.float32))
        R._layer_cache[key] = layers
    L = R._layer_cache[key][int(clamp((d + 3) / 12, 0, 0.999) * 3)]
    arr = np.asarray(img).astype(np.float32)
    out = 255 - (255 - arr) * (255 - L * a * 2.2).clip(0, 255) / 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# ----------------------------------------------------------------------------- outputs


def encode(R, out, f_start, f_end, preset="medium", crf=17):
    W, H, fps = R.W, R.H, R.fps
    t0, t1 = f_start / fps, f_end / fps
    plan = R.plan
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", R.spine_a]
    filt, inputs = [], 2
    amix = ["[1:a]"]
    mus = plan.get("music")
    if mus and mus.get("src"):
        cmd += ["-stream_loop", "-1", "-ss", f"{float(mus.get('in', 0)) + t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", R.m(mus["src"])]
        filt.append(f"[{inputs}:a]volume={float(mus.get('gain_db', -20))}dB,afade=t=out:st={max(0, t1 - t0 - 1.0):.3f}:d=1.0[m]")
        amix.append("[m]")
        inputs += 1
    for i, sfx in enumerate(plan.get("sfx", [])):
        to = R.tl.out(float(sfx["t"])) if sfx.get("time") != "output" else float(sfx["t"])
        if not (t0 <= to < t1):
            continue
        cmd += ["-i", R.m(sfx["src"])]
        ms = int((to - t0) * 1000)
        filt.append(f"[{inputs}:a]volume={float(sfx.get('gain_db', -6))}dB,adelay={ms}|{ms}[s{i}]")
        amix.append(f"[s{i}]")
        inputs += 1
    if len(amix) > 1:
        filt.append("".join(amix) + f"amix=inputs={len(amix)}:duration=first:normalize=0[aout]")
        cmd += ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", "-shortest", out]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    n = f_end - f_start
    try:
        for i, f in enumerate(range(f_start, f_end)):
            proc.stdin.write(np.asarray(R.frame(f), np.uint8).tobytes())
            if i % 30 == 0:
                print(f"  frame {i}/{n}  ({f / fps:.1f}s)", flush=True)
    except BrokenPipeError:
        pass
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "replace")
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit("encode failed:\n" + err[-3000:])
    print("wrote", out)


def storyboard(R, outdir):
    fps = R.fps
    times = []
    for s in R.shots:
        times.append(((s["f0"] + s["f1"]) // 2, f"{s.get('kind', 'aroll')}"))
    for c in R.captions:
        f = int(min(c["o1"] - 1 / fps, max(w["o"] for w in c["words"]) + 8 / fps) * fps)
        times.append((f, "caption"))
    times.sort()
    picked = []
    for f, lab in times:
        if not picked or f - picked[-1][0] >= 6:
            picked.append((f, lab))
    tw = 270
    th = int(tw * R.H / R.W)
    cols = 6
    rows = (len(picked) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 46)), (250, 250, 250))
    d = ImageDraw.Draw(sheet)
    fnt = get_font(resolve_font("regular"), 15)
    for i, (f, lab) in enumerate(picked):
        im = R.frame(min(f, R.nframes - 1)).resize((tw, th), Image.BILINEAR)
        x, y = (i % cols) * tw, (i // cols) * (th + 46)
        sheet.paste(im, (x, y))
        s = R.shot_at(f)
        cap = next((c for c in R.captions if c["o0"] <= f / fps < c["o1"]), None)
        txt = " ".join(str(w["w"]) for w in cap["words"]) if cap else ""
        d.text((x + 5, y + th + 4), f"{f / fps:5.2f}s · {s.get('kind', 'aroll')}", fill=(20, 20, 20), font=fnt)
        d.text((x + 5, y + th + 23), txt[:34], fill=(90, 90, 90), font=fnt)
    out = os.path.join(outdir, "storyboard.jpg")
    sheet.save(out, quality=88)
    print("wrote", out, f"({len(picked)} frames)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out")
    ap.add_argument("--preview", action="store_true", help="540x960, fast encode")
    ap.add_argument("--range", nargs=2, type=float, metavar=("START", "END"), help="output seconds")
    ap.add_argument("--at", help="comma-separated output seconds -> PNG stills")
    ap.add_argument("--storyboard", action="store_true")
    ap.add_argument("--scale", type=float, help="override output scale (e.g. 0.5)")
    a = ap.parse_args()
    plan_path = os.path.abspath(a.plan)
    plan_dir = os.path.dirname(plan_path)
    plan = json.load(open(plan_path, encoding="utf-8"))
    out_cfg = plan.get("output", {})
    W, H, fps = int(out_cfg.get("w", 1080)), int(out_cfg.get("h", 1920)), int(out_cfg.get("fps", 30))
    scale = a.scale or (0.5 if (a.preview or a.storyboard) else 1.0)
    W, H = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
    work = os.path.join(plan_dir, "work")
    rdir = os.path.join(plan_dir, "renders")
    os.makedirs(work, exist_ok=True)
    os.makedirs(rdir, exist_ok=True)
    R = Renderer(plan, plan_dir, W, H, fps, work)
    print(f"timeline: {R.dur:.2f}s, {R.nframes} frames, {len(R.shots)} shots, {len(R.captions)} captions, {W}x{H}")
    try:
        if a.storyboard:
            storyboard(R, rdir)
        elif a.at:
            for t in [float(x) for x in a.at.split(",") if x.strip()]:
                f = min(R.nframes - 1, int(round(t * fps)))
                p = os.path.join(rdir, f"still_{t:06.2f}.png")
                R.frame(f).save(p)
                print("wrote", p)
        else:
            f0, f1 = 0, R.nframes
            if a.range:
                f0, f1 = int(a.range[0] * fps), min(R.nframes, int(a.range[1] * fps))
            out = a.out or os.path.join(rdir, "preview.mp4" if a.preview else "final.mp4")
            encode(R, out, f0, f1, "veryfast" if a.preview else "medium", 23 if a.preview else 17)
    finally:
        R.readers.close()


if __name__ == "__main__":
    main()
