"""Name-triggered B-roll for reel-short.

When the speaker says a name (Abraham, Jacob, Moses, Jerusalem ...), cut to a picture of it ON THE WORD:
the cutaway lands 2 frames before the name's spoken start (the same lead the captions use) and holds
for ~1.5-2.4 s, then slides back to the speaker. Consecutive names ("Abraham, Isaac and Jacob") become a
fast montage, one picture per name, joined by alternating slides.

  python -I broll_names.py detect PROJECT [--names "Abraham,Jacob"] [--include places] [--repeat-gap 8]
      finds every name in plan.json captions (word-level times) -> PROJECT/broll_names.json + a table
  python -I broll_names.py fetch PROJECT [--sources wikimedia,openverse,pexels,pixabay] [--per 2] [--video]
      searches open sources, downloads candidates to PROJECT/broll/names/<name>/, makes a generated
      title card for every name, writes renders/broll_names_sheet.jpg (contact sheet) + broll_credits.txt
      [--gen-cmd "python C:/x/gen.py"]: also run your own image generator: it is called with
      --prompt "<prompt>" --out "<file.png>" and must write that file
      [--offline]: only the generated cards (no network)
  python -I broll_names.py apply PROJECT [--style full|framed] [--treat desat+grain] [--rebase]
      writes the cutaway shots into plan.json (splitting whatever shot they land on). Re-runnable:
      the shots as they were before the first apply are kept in plan["_shots_before_names"].
  python -I broll_names.py clear PROJECT       removes the name shots again (restores the saved shots)

Sources (all free; only licences that allow commercial use and editing are kept):
  wikimedia  Wikimedia Commons, classical paintings, public domain / CC0 / CC BY(-SA) (no key)  <- best for Bible names
  openverse  Openverse (CC search engine, no key)
  pexels     Pexels photos (+ videos with --video); needs env PEXELS_API_KEY  (free key: pexels.com/api)
  pixabay    Pixabay photos (+ videos with --video); needs env PIXABAY_API_KEY (free key: pixabay.com/api/docs)
  card       generated title card (always made; the fallback when nothing is found)
"""
import argparse
import copy
import io
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX_PATH = os.path.join(SKILL, "assets", "broll_names.json")
FONTS = os.path.join(SKILL, "fonts")
UA = "reel-short-broll/1.0 (local video editing script; python urllib)"
MAX_BYTES = 25 * 1024 * 1024


# ----------------------------------------------------------------------------- small helpers

def load_json(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save_json(p, obj):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def clean_tok(w):
    w = re.sub(r"[^\w'’-]", "", str(w)).strip("'’-")
    return re.sub(r"['’]s?$", "", w)


def http_get(url, headers=None, timeout=30, limit=MAX_BYTES, tries=4):
    """polite GET: a short pause before every request, and back-off + retry on 429 / 5xx"""
    import time
    import urllib.error
    h = {"User-Agent": UA}
    h.update(headers or {})
    for k in range(tries):
        time.sleep(0.6)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                data = r.read(limit + 1)
            break
        except urllib.error.HTTPError as ex:
            if ex.code not in (429, 500, 502, 503, 504) or k == tries - 1:
                raise
            wait = ex.headers.get("Retry-After")
            time.sleep(min(30.0, float(wait)) if wait and wait.isdigit() else 3.0 * (k + 1) ** 2)
    if len(data) > limit:
        raise IOError("file too large")
    return data


def http_json(url, headers=None):
    return json.loads(http_get(url, headers, limit=8 * 1024 * 1024).decode("utf-8"))


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(s or ""))).strip()


class Timeline:
    """source seconds -> output seconds (same mapping as render.py)"""

    def __init__(self, plan):
        keeps = plan["spine"].get("keep") or [[0.0, 1e9]]
        self.keeps = [(float(a), float(b)) for a, b in keeps if b - a > 0.02]
        self.offsets, o = [], 0.0
        for a, b in self.keeps:
            self.offsets.append(o)
            o += b - a
        self.duration = o

    def range_of(self, t):
        for i, (a, b) in enumerate(self.keeps):
            if a - 1e-6 <= t < b:
                return i
        return None

    def out(self, t):
        i = self.range_of(t)
        if i is not None:
            return self.offsets[i] + (t - self.keeps[i][0])
        nxt = [(a, o) for (a, b), o in zip(self.keeps, self.offsets) if a > t]
        return min(nxt)[1] if nxt else self.duration

    def reach(self, t0, length):
        """source time `length` output-seconds after source t0, continuing into following kept ranges
        only while they also run forward in source time (so plan times still map back correctly)"""
        i = self.range_of(t0)
        left, t = length, t0
        while i is not None:
            a, b = self.keeps[i]
            if t + left <= b:
                return t + left
            left -= b - t
            if i + 1 >= len(self.keeps) or self.keeps[i + 1][0] < b - 1e-6:
                return b
            i += 1
            t = self.keeps[i][0]
        return t0 + length


def project_paths(proj):
    proj = os.path.abspath(proj)
    if proj.lower().endswith(".json"):
        proj = os.path.dirname(proj)
    return proj, os.path.join(proj, "plan.json"), os.path.join(proj, "broll_names.json")


def lexicon(include, only):
    lex = load_json(LEX_PATH, {})
    groups = ["people"] + [g for g in ("places",) if g in include or "all" in include]
    names = {}
    for g in groups:
        for k, v in lex.get(g, {}).items():
            if v.get("default", True) is False and "all" not in include:
                continue
            names[k] = dict(v, group=g)
    if only:  # explicit list: those names only (unknown names are allowed: they get default queries)
        allk = {**lex.get("places", {}), **lex.get("people", {})}
        keep = {}
        for low in only:
            hit = next((k for k in allk if k.lower() == low), None)
            if hit:
                keep[hit] = dict(allk[hit], group="people" if hit in lex.get("people", {}) else "places")
            else:
                nm = " ".join(x.capitalize() for x in low.split())
                keep[nm] = {"tag": "", "art": f"{nm} painting bible", "stock": nm, "group": "custom"}
        names = keep
    return names


def preset_accent(plan):
    acc = (plan.get("style") or {}).get("accent")
    if acc:
        return acc
    pres = load_json(os.path.join(SKILL, "assets", "presets.json"), {})
    stack = [pres]
    while stack:
        d = stack.pop()
        if isinstance(d, dict):
            v = d.get(plan.get("preset"))
            if isinstance(v, dict) and v.get("accent"):
                return v["accent"]
            stack.extend(x for x in d.values() if isinstance(x, dict))
    return "#E8C27A"


# ----------------------------------------------------------------------------- detect

def cmd_detect(a):
    proj, plan_p, data_p = project_paths(a.project)
    plan = load_json(plan_p)
    if not plan:
        sys.exit(f"no plan.json in {proj}: run plan.py first")
    only = [x.strip().lower() for x in (a.names or "").split(",") if x.strip()]
    include = [x.strip().lower() for x in (a.include or "").split(",") if x.strip()]
    names = lexicon(include, only)
    index = {}
    for k, v in names.items():
        for form in [k] + list(v.get("alias", [])):
            index[tuple(form.lower().split())] = k
    maxn = max((len(x) for x in index), default=1)
    tl = Timeline(plan)

    words = []
    for ci, c in enumerate(plan.get("captions", [])):
        for w in c.get("words", []):
            if str(w.get("w", "")).strip() and "t" in w:
                words.append(dict(w, _ci=ci))
    words.sort(key=lambda w: float(w["t"]))
    mentions, i = [], 0
    while i < len(words):
        hit = None
        for n in range(min(maxn, len(words) - i), 0, -1):
            toks = [clean_tok(w["w"]) for w in words[i:i + n]]
            key = tuple(t.lower() for t in toks)
            if key in index:
                hit = (n, index[key], toks)
                break
        if not hit:
            i += 1
            continue
        n, name, toks = hit
        w0, w1 = words[i], words[i + n - 1]
        prev = words[i - 1]["w"] if i > 0 else "."
        sent_start = i == 0 or bool(re.search(r"[.?!:]\W*$", str(prev).strip()))
        why = ""
        if not toks[0][:1].isupper():
            why = "lower-case (not a name?)"
        elif names[name].get("ambiguous") and sent_start:
            why = "ambiguous word at sentence start"
        t, e = float(w0["t"]), float(w1.get("e", float(w1["t"]) + 0.3))
        if tl.range_of(t) is None:
            why = why or "cut from the edit"
        ctx = " ".join(str(w["w"]).strip() for w in words[max(0, i - 4): i + n + 4])
        mentions.append({"name": name, "word": " ".join(str(w["w"]).strip() for w in words[i:i + n]),
                         "t": round(t, 3), "e": round(e, 3), "out": round(tl.out(t), 3), "use": not why,
                         "why": why, "pick": None, "context": ctx})
        i += n
    # the same name again soon -> skip (keeps the picture from flickering back)
    # ...unless it is part of a spoken list ("Abraham, Isaac and Jacob"), which becomes a montage
    last = {}
    srt = sorted(mentions, key=lambda m: m["out"])
    for j, m in enumerate(srt):
        if not m["use"]:
            continue
        in_list = any(abs(o["out"] - m["out"]) < a.list_gap and o["name"] != m["name"]
                      for o in srt[max(0, j - 1): j + 2] if o is not m)
        if m["name"] in last and m["out"] - last[m["name"]] < a.repeat_gap and not in_list:
            m["use"], m["why"] = False, f"repeat within {a.repeat_gap:g}s"
            continue
        last[m["name"]] = m["out"]

    old = load_json(data_p, {}) or {}
    old_names = old.get("names", {})
    old_m = {(m["name"], round(m["t"], 2)): m for m in old.get("mentions", [])}
    for m in mentions:  # keep manual decisions from an earlier run
        o = old_m.get((m["name"], round(m["t"], 2)))
        if o and o.get("manual"):
            m.update(use=o["use"], pick=o.get("pick"), why=o.get("why", ""), manual=True)
    out_names = {}
    for k in sorted({m["name"] for m in mentions}):
        v, pv = names[k], old_names.get(k, {})
        out_names[k] = {"slug": slug(k), "tag": pv.get("tag", v.get("tag", "")), "art": pv.get("art", v.get("art", f"{k} painting")),
                        "stock": pv.get("stock", v.get("stock", k)), "group": v.get("group"),
                        "candidates": pv.get("candidates", [])}
    data = {"fps": plan.get("output", {}).get("fps", 30), "names": out_names,
            "mentions": sorted(mentions, key=lambda m: m["out"])}
    save_json(data_p, data)

    print(f"{len(mentions)} name mentions ({sum(m['use'] for m in mentions)} used) -> {data_p}")
    print(f"{'out':>7} {'src':>7}  {'name':<16} {'use':<4} context")
    for m in data["mentions"]:
        print(f"{m['out']:7.2f} {m['t']:7.2f}  {m['name']:<16} {'yes' if m['use'] else 'no':<4} "
              f"{m['context']}" + (f"   [{m['why']}]" if m["why"] else ""))


# ----------------------------------------------------------------------------- sources

def ok_licence(s):
    s = str(s or "").lower()
    if re.search(r"\bnc\b|\bnd\b|non-?commercial|no ?deriv", s):
        return False
    return bool(re.search(r"public domain|\bpd\b|pdm|cc0|cc[ -]by", s))


def relevant(name, title):
    """the subject must be in the title, and not only as an artist's first name
    ("Abraham van Strij (1753-1826) - Cottage Interior", "Abraham Janssens - Hl. Magdalena")"""
    if not name:
        return True
    t = re.sub(r"\.(jpe?g|png|tiff?|webp)$", "", str(title or ""), flags=re.I)
    words = [w for w in name.lower().split() if len(w) > 2]
    if not all(w in t.lower() for w in words):
        return False
    head, _, rest = t.partition(" - ")
    if re.match(rf"^{re.escape(name)}\s+(van|de|der|von|ter|den|du|le|la)?\s*[A-Z]\w+", t, flags=re.I) and \
            (re.search(r"\(\d{4}", head) or (rest and name.lower() not in rest.lower())):
        return False
    return True


def src_wikimedia(query, n, name=None):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
                                "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": 6, "gsrlimit": 20,
                                "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1280})
    js = http_json("https://commons.wikimedia.org/w/api.php?" + q)
    pages = sorted((js.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = (md.get("LicenseShortName") or {}).get("value", "")
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp", "image/tiff") or not ok_licence(lic):
            continue
        if not relevant(name, p.get("title", "").replace("File:", "")):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < 500:
            continue
        out.append({"url": ii.get("thumburl") or ii.get("url"), "source": "wikimedia", "licence": lic,
                    "author": strip_html((md.get("Artist") or {}).get("value", ""))[:120],
                    "title": p.get("title", "").replace("File:", ""), "page": ii.get("descriptionurl", "")})
        if len(out) >= n:
            break
    return out


def src_openverse(query, n, name=None):
    q = urllib.parse.urlencode({"q": query, "page_size": 20, "mature": "false", "license_type": "commercial,modification"})
    js = http_json("https://api.openverse.org/v1/images/?" + q)
    out = []
    for r in js.get("results", []):
        if min(r.get("width") or 0, r.get("height") or 0) < 500 or not relevant(name, r.get("title", "")):
            continue
        out.append({"url": r.get("url"), "source": "openverse/" + str(r.get("provider", "")),
                    "licence": f"CC {str(r.get('license', '')).upper()} {r.get('license_version') or ''}".strip(),
                    "author": str(r.get("creator") or "")[:120], "title": r.get("title", ""), "page": r.get("foreign_landing_url", "")})
        if len(out) >= n:
            break
    return out


def src_pexels(query, n, video=False):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return None
    h = {"Authorization": key}
    out = []
    if video:
        js = http_json("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
            {"query": query, "orientation": "portrait", "per_page": n, "size": "medium"}), h)
        for v in js.get("videos", []):
            files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and 0 < (f.get("height") or 0) <= 1920]
            if not files:
                continue
            f = max(files, key=lambda f: f.get("height") or 0)
            out.append({"url": f["link"], "source": "pexels-video", "licence": "Pexels License",
                        "author": (v.get("user") or {}).get("name", ""), "page": v.get("url", ""), "video": True,
                        "duration": v.get("duration")})
        return out[:n]
    js = http_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": "portrait", "per_page": n}), h)
    for p in js.get("photos", []):
        out.append({"url": p["src"].get("large2x") or p["src"].get("original"), "source": "pexels", "licence": "Pexels License",
                    "author": p.get("photographer", ""), "page": p.get("url", ""), "title": p.get("alt", "")})
    return out[:n]


def src_pixabay(query, n, video=False):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    if video:
        js = http_json("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": key, "q": query, "per_page": max(3, n)}))
        return [{"url": (h.get("videos", {}).get("medium") or {}).get("url"), "source": "pixabay-video", "licence": "Pixabay Content License",
                 "author": h.get("user", ""), "page": h.get("pageURL", ""), "video": True, "duration": h.get("duration")}
                for h in js.get("hits", []) if (h.get("videos", {}).get("medium") or {}).get("url")][:n]
    js = http_json("https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": key, "q": query, "image_type": "photo", "orientation": "vertical", "per_page": max(3, n), "safesearch": "true"}))
    return [{"url": h.get("largeImageURL"), "source": "pixabay", "licence": "Pixabay Content License", "author": h.get("user", ""),
             "page": h.get("pageURL", ""), "title": h.get("tags", "")} for h in js.get("hits", [])][:n]


# ----------------------------------------------------------------------------- generated card

def font(name, size):
    try:
        return ImageFont.truetype(os.path.join(FONTS, name), size)
    except OSError:
        return ImageFont.load_default()


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_card(name, tag, accent, out, W=1080, H=1920):
    """an editorial title card: warm dark ground, accent glow, huge serif name, tracked tag line, grain.
    The name sits in the upper third so the captions (lower centre) stay clear."""
    acc = hexrgb(accent)
    cy = H * 0.27
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(glow)
    for r, k in ((900, 0.10), (620, 0.16), (380, 0.22)):
        d.ellipse([W / 2 - r, cy - r, W / 2 + r, cy + r], fill=tuple(int(v * k) for v in acc))
    img = ImageChops.add(Image.new("RGB", (W, H), (10, 9, 8)), glow.filter(ImageFilter.GaussianBlur(160)))
    d = ImageDraw.Draw(img)
    size = 230
    f = font("PlayfairDisplay-Bold.ttf", size)
    while d.textlength(name, font=f) > W * 0.84 and size > 80:
        size -= 10
        f = font("PlayfairDisplay-Bold.ttf", size)
    d.text((W / 2, cy), name, font=f, fill=(246, 240, 230), anchor="mm")
    if tag:
        d.text((W / 2, cy + size * 0.75), " ".join(tag.upper()), font=font("Inter-SemiBold.ttf", 30), fill=acc, anchor="mm")
    lw = int(W * 0.08)
    d.line([(W / 2 - lw, cy - size * 0.78), (W / 2 + lw, cy - size * 0.78)], fill=acc, width=3)
    img = Image.blend(img, Image.effect_noise((W, H), 40).convert("RGB"), 0.05)
    img.save(out, quality=92)
    return out


# ----------------------------------------------------------------------------- fetch

def save_media(c, folder, stem):
    data = http_get(c["url"], timeout=60)
    if c.get("video"):
        p = os.path.join(folder, stem + ".mp4")
        with open(p, "wb") as fh:
            fh.write(data)
        return p
    im = Image.open(io.BytesIO(data))
    im.load()
    im = im.convert("RGB")
    if max(im.size) > 2400:
        im.thumbnail((2400, 2400))
    p = os.path.join(folder, stem + ".jpg")
    im.save(p, quality=92)
    return p


def thumb(path, w=180, h=320):
    try:
        if path.lower().endswith(".mp4"):
            p = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", path, "-frames:v", "1", "-f", "image2pipe",
                                "-vcodec", "png", "-"], capture_output=True)
            im = Image.open(io.BytesIO(p.stdout)).convert("RGB")
        else:
            im = Image.open(path).convert("RGB")
    except Exception:
        return Image.new("RGB", (w, h), (60, 0, 0))
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * s)), max(h, int(im.height * s))))
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def contact_sheet(proj, data):
    rows = [(k, v) for k, v in data["names"].items() if v.get("candidates")]
    if not rows:
        return None
    tw, th, pad, lab = 180, 320, 14, 230
    cols = max(len(v["candidates"]) for _, v in rows)
    W, H = lab + cols * (tw + pad) + pad, len(rows) * (th + 44 + pad) + pad
    sheet = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    fb, fs = font("Inter-SemiBold.ttf", 28), font("Inter-Regular.ttf", 17)
    for r, (k, v) in enumerate(rows):
        y = pad + r * (th + 44 + pad)
        n_used = sum(1 for m in data["mentions"] if m["name"] == k and m["use"])
        d.text((pad, y + 6), k, font=fb, fill=(240, 240, 240))
        d.text((pad, y + 44), f"{n_used} cutaway(s)", font=fs, fill=(150, 150, 150))
        for i, c in enumerate(v["candidates"]):
            x = lab + pad + i * (tw + pad)
            sheet.paste(thumb(os.path.join(proj, c["file"]), tw, th), (x, y))
            d.rectangle([x, y, x + 34, y + 28], fill=(0, 0, 0))
            d.text((x + 8, y + 3), str(i), font=fs, fill=(255, 220, 120))
            d.text((x, y + th + 6), c["source"][:22], font=fs, fill=(190, 190, 190))
    out = os.path.join(proj, "renders", "broll_names_sheet.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=88)
    return out


def cmd_fetch(a):
    proj, plan_p, data_p = project_paths(a.project)
    plan, data = load_json(plan_p), load_json(data_p)
    if not data:
        sys.exit("run detect first")
    accent = a.accent or preset_accent(plan)
    sources = [s.strip() for s in a.sources.split(",") if s.strip()]
    wanted = {m["name"] for m in data["mentions"] if m["use"]}
    notes = set()
    for name, v in data["names"].items():
        if name not in wanted:
            continue
        folder = os.path.join(proj, "broll", "names", v["slug"])
        os.makedirs(folder, exist_ok=True)
        cands = [] if a.refresh else [c for c in v.get("candidates", []) if c["source"] != "card"
                                      and os.path.exists(os.path.join(proj, c["file"]))]
        have = {c.get("url") for c in cands}
        if not a.offline:
            for s in sources:
                q = v["art"] if s in ("wikimedia", "openverse") else v["stock"]
                if not q:
                    continue
                try:
                    found = {"wikimedia": lambda: src_wikimedia(q, a.per, name), "openverse": lambda: src_openverse(q, a.per, name),
                             "pexels": lambda: src_pexels(q, a.per, a.video), "pixabay": lambda: src_pixabay(q, a.per, a.video)}[s]()
                except KeyError:
                    print(f"  unknown source {s}")
                    continue
                except Exception as ex:
                    print(f"  {name}: {s} failed ({ex})")
                    continue
                if found is None:
                    notes.add(f"{s}: skipped, no {s.upper()}_API_KEY set")
                    continue
                for c in found:
                    if not c.get("url") or c["url"] in have or len(cands) >= a.max:
                        continue
                    stem = f"{v['slug']}_{len(cands)}_{s}"
                    try:
                        p = save_media(c, folder, stem)
                    except Exception as ex:
                        print(f"  {name}: download failed from {s} ({ex})")
                        continue
                    c["file"] = os.path.relpath(p, proj).replace("\\", "/")
                    cands.append(c)
                    have.add(c["url"])
            if a.gen_cmd and not any(c["source"] == "generated" for c in cands):
                out = os.path.join(folder, f"{v['slug']}_gen.png")
                prompt = (v.get("prompt") or f"{name} from the Bible, {v.get('tag', '')}, classical oil painting, dramatic "
                          f"chiaroscuro light, cinematic, vertical 9:16 composition, no text")
                try:
                    subprocess.run(a.gen_cmd.split() + ["--prompt", prompt, "--out", out], check=True, timeout=900)
                    if os.path.exists(out):
                        cands.append({"file": os.path.relpath(out, proj).replace("\\", "/"), "source": "generated",
                                      "licence": "generated", "author": "", "prompt": prompt})
                except Exception as ex:
                    print(f"  {name}: generator failed ({ex})")
        card = make_card(name, v.get("tag", ""), accent, os.path.join(folder, f"{v['slug']}_card.jpg"))
        cands.append({"file": os.path.relpath(card, proj).replace("\\", "/"), "source": "card", "licence": "generated", "author": ""})
        v["candidates"] = cands
        real = len(cands) - 1
        print(f"  {name:<16} {real} picture(s){'' if real else '  -> generated card only'}")
    save_json(data_p, data)
    for n in sorted(notes):
        print("  note:", n)
    sheet = contact_sheet(proj, data)
    credits = []
    for k, v in data["names"].items():
        for i, c in enumerate(v.get("candidates", [])):
            if c["source"] not in ("card", "generated"):
                credits.append(f"{k} [{i}] {c.get('title', '')} | {c.get('author', '')} | {c['licence']} | {c.get('page', '')}")
    with open(os.path.join(proj, "broll_credits.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(credits) + "\n")
    print(f"contact sheet -> {sheet}\ncredits -> {os.path.join(proj, 'broll_credits.txt')}")


# ----------------------------------------------------------------------------- apply

def split_shots(shots, w0, w1, wo0, wo1, ret_trans):
    """remove [w0,w1) (source; output-time shots use [wo0,wo1)) from every shot, splitting where needed"""
    new = []
    for sh in shots:
        a0, a1 = (wo0, wo1) if sh.get("time") == "output" else (w0, w1)
        t0, t1 = float(sh["t0"]), float(sh["t1"])
        if t1 <= a0 + 1e-4 or t0 >= a1 - 1e-4:
            new.append(sh)
            continue
        if t0 < a0:
            new.append(dict(sh, t1=round(a0, 3)))
        if t1 > a1:
            after = dict(sh, t0=round(a1, 3), trans=ret_trans)
            if sh.get("kind") == "broll":
                after["in"] = round(float(sh.get("in", 0)) + (a1 - t0), 3)
            new.append(after)
    return [s for s in new if float(s["t1"]) - float(s["t0"]) > 0.05]


def cmd_apply(a):
    proj, plan_p, data_p = project_paths(a.project)
    plan, data = load_json(plan_p), load_json(data_p)
    if not data:
        sys.exit("run detect + fetch first")
    fps = float(plan.get("output", {}).get("fps", 30))
    lead = 2.0 / fps
    tl = Timeline(plan)
    if "_shots_before_names" in plan and not a.rebase:
        shots = copy.deepcopy(plan["_shots_before_names"])
    else:
        shots = [s for s in plan.get("shots", []) if not s.get("auto_name")]
    plan["_shots_before_names"] = copy.deepcopy(shots)
    plan["media"] = {k: v for k, v in plan.get("media", {}).items() if not k.startswith("name_")}
    okey = lambda s: float(s["t0"]) if s.get("time") == "output" else tl.out(float(s["t0"]))

    use = sorted([m for m in data["mentions"] if m["use"]], key=lambda m: m["out"])
    count, wins = {}, []
    for i, m in enumerate(use):
        cands = data["names"].get(m["name"], {}).get("candidates", [])
        if not cands:
            print(f"  {m['out']:6.2f}  {m['name']}: no candidates (run fetch) -> skipped")
            continue
        real = [c for c in cands if c["source"] != "card"] or cands
        k = count.get(m["name"], 0)
        count[m["name"]] = k + 1
        pick = m.get("pick")
        ci = pick if isinstance(pick, int) and 0 <= pick < len(cands) else cands.index(real[k % len(real)])
        r = tl.range_of(m["t"])
        if r is None:
            continue
        b0 = max(tl.keeps[r][0], m["t"] - lead)
        o0 = tl.out(b0)
        hold = min(max(tl.out(m["e"]) - o0 + a.tail, a.min_hold), a.max_hold)
        if i + 1 < len(use):  # never run into the next name's picture
            hold = min(hold, use[i + 1]["out"] - lead - o0)
        b1 = tl.reach(b0, max(0.0, hold))
        if o0 > tl.duration - a.end_guard:
            print(f"  {m['out']:6.2f}  {m['name']}: in the last {a.end_guard:g}s (the reel ends on the speaker) -> skipped")
            continue
        if tl.out(b1) - o0 < a.min_shot:
            print(f"  {m['out']:6.2f}  {m['name']}: only {b1 - b0:.2f}s before the next cut/name -> skipped")
            continue
        wins.append((m, ci, cands[ci], round(b0, 3), round(b1, 3)))

    rets, inserted, prev_end, side = ["slide-left", "slide-up"], [], None, 0
    for j, (m, ci, c, b0, b1) in enumerate(wins):
        shots = split_shots(shots, b0, b1, tl.out(b0), tl.out(b1), rets[j % 2])
        mid = f"name_{slug(m['name'])}_{ci}"
        plan["media"][mid] = c["file"]
        montage = prev_end is not None and abs(prev_end - b0) < 0.02
        tin = ["slide-left", "slide-right"][side % 2] if montage else a.trans
        side += 1 if montage else 0
        is_vid = c["file"].lower().endswith(".mp4")
        if a.style == "framed":
            sh = {"t0": b0, "t1": b1, "kind": "design", "bg": "black", "trans": tin,
                  "media": {"src": mid, "style": a.frame, "treat": "none" if is_vid else "desat", "loop": is_vid},
                  "labels": [{"text": m["name"], "x": 0.5, "y": 0.865, "size": 40, "font": "bold", "caps": True,
                              "tracking": 0.18, "color": "white"}],
                  "decor": ["sparkles"], "auto_name": m["name"]}
            tag = data["names"][m["name"]].get("tag")
            if tag:
                sh["labels"].append({"text": tag, "x": 0.5, "y": 0.895, "size": 24, "caps": True, "tracking": 0.2,
                                     "color": "accent", "in": 0.15})
        else:
            sh = {"t0": b0, "t1": b1, "kind": "broll", "src": mid, "in": 0, "loop": is_vid,
                  "treat": "none" if c["source"] == "card" else a.treat, "zoom": [1.0, 1.08], "gradient": 0.9,
                  "trans": tin, "auto_name": m["name"]}
        shots.append(sh)
        shots.sort(key=okey)
        prev_end = b1
        inserted.append((m, c, b0, b1, tin))

    plan["shots"] = sorted(shots, key=okey)
    save_json(plan_p, plan)
    print(f"{len(inserted)} name cutaways written to {plan_p}  (style {a.style})")
    print(f"{'out':>7} {'src':>7} {'len':>5}  {'name':<16} {'trans':<11} picture")
    for m, c, b0, b1, tin in inserted:
        print(f"{tl.out(b0):7.2f} {b0:7.2f} {tl.out(b1) - tl.out(b0):5.2f}  {m['name']:<16} {tin:<11} {c['file']}  ({c['source']})")
    print("next: re-run sfx.py (adds the whoosh on every zoom-in), then render.py --storyboard")


def cmd_clear(a):
    _, plan_p, _ = project_paths(a.project)
    plan = load_json(plan_p)
    if "_shots_before_names" in plan:
        plan["shots"] = plan.pop("_shots_before_names")
    else:
        plan["shots"] = [s for s in plan.get("shots", []) if not s.get("auto_name")]
    plan["media"] = {k: v for k, v in plan.get("media", {}).items() if not k.startswith("name_")}
    save_json(plan_p, plan)
    print("name cutaways removed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect")
    d.add_argument("project")
    d.add_argument("--names", help="comma list: only these names (names not in the lexicon are allowed)")
    d.add_argument("--include", default="", help="places, all (all = also default:false names like Jesus/God)")
    d.add_argument("--repeat-gap", type=float, default=8.0, help="skip the same name again within N output seconds")
    d.add_argument("--list-gap", type=float, default=1.2, help="names closer than this form a list/montage (no repeat skip)")
    f = sub.add_parser("fetch")
    f.add_argument("project")
    f.add_argument("--sources", default="wikimedia,openverse,pexels,pixabay")
    f.add_argument("--per", type=int, default=2, help="candidates per source")
    f.add_argument("--max", type=int, default=5, help="max downloaded candidates per name")
    f.add_argument("--video", action="store_true", help="Pexels/Pixabay: search videos instead of photos")
    f.add_argument("--gen-cmd", help='your image generator; called with --prompt "..." --out file.png')
    f.add_argument("--offline", action="store_true", help="no network: generated cards only")
    f.add_argument("--refresh", action="store_true", help="forget earlier candidates and search again")
    f.add_argument("--accent", help="card accent colour (default: the plan's accent)")
    p = sub.add_parser("apply")
    p.add_argument("project")
    p.add_argument("--style", choices=["full", "framed"], default="full")
    p.add_argument("--frame", default="polaroid", help="framed style: polaroid, porthole, rounded, longshadow, tilt, window")
    p.add_argument("--treat", default="desat+grain", help="full style B-roll treatment (rule book: grade toward neutral)")
    p.add_argument("--trans", default="zoom", help="transition into a cutaway (rule book: zoom into B-roll)")
    p.add_argument("--min-hold", type=float, default=1.5)
    p.add_argument("--max-hold", type=float, default=2.4)
    p.add_argument("--tail", type=float, default=0.7, help="hold at least this long after the name ends")
    p.add_argument("--min-shot", type=float, default=0.35, help="shorter windows are skipped")
    p.add_argument("--end-guard", type=float, default=1.5, help="no cutaway starting in the last N s (end on A-roll)")
    p.add_argument("--rebase", action="store_true", help="use the current shots (minus name shots) as the new base")
    c = sub.add_parser("clear")
    c.add_argument("project")
    a = ap.parse_args()
    {"detect": cmd_detect, "fetch": cmd_fetch, "apply": cmd_apply, "clear": cmd_clear}[a.cmd](a)


if __name__ == "__main__":
    main()
