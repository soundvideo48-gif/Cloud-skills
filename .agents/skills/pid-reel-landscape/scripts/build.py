"""PID reel (Landscape) timeline builder: the documentary "storytelling" edit grammar applied to one talking-head video.
Usage: python -I build.py <project dir> [--portrait]
Reads  <project>/transcript.json (word level, s/e seconds; forced-aligned), <project>/meta.json and <project>/beats.py.
Writes <project>/timeline.js + sfx_plan.json (16:9, logical 1276x718) or, with --portrait, timeline_v.js + sfx_plan_v.json
(9:16, logical 718x1276: footage scaled up and framed on the speaker, captions centred in the band above the head).
meta.json: {"frames": <footage frame count>, "head": [cx, top] (speaker head centre x and top y, landscape logical units),
            "hide": [word indices never shown], "endcard": ["line 1", "line 2"], "portrait_scale": 1.6}
beats.py is plain Python run inside this namespace: it calls the devices below (cond, payload_box, serif_line, behind, shirt,
negative, flashcut, burn, blockwipe, photo, sfx) with word indices i (f(i) = the word's frame, txt(i) = its text).
Use Y(landscape_value, portrait_value) for any position that differs between the two layouts."""
import json, sys, os
from PIL import ImageFont
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = sys.argv[1]; PORTRAIT = "--portrait" in sys.argv
META = json.load(open(os.path.join(P, "meta.json"), encoding="utf-8"))
LW, LH = (718, 1276) if PORTRAIT else (1276, 718)
Y = lambda land, port: port if PORTRAIT else land          # a position that differs between the two layouts

FPS = 24
W = json.load(open(os.path.join(P, "transcript.json"), encoding="utf-8"))
W = W.get("words") or [x for s in W["segments"] for x in s["words"]]
FOOT = META["frames"]            # footage frames
END = FOOT + 72                  # 3 s end card after the footage
f = lambda i: round(W[i]["s"] * FPS)
txt = lambda i: W[i]["w"].strip()
HIDE = set(META.get("hide", []))
HEAD_CX, HEAD_TOP = META.get("head", [600, 83])
PS = META.get("portrait_scale", 1.6)
PLATE_V = [round(LW / 2 - HEAD_CX * PS), round(1276 - 718 * PS), round(1276 * PS), round(718 * PS)]   # portrait footage rect
HEAD_TOP_P = PLATE_V[1] + HEAD_TOP * PS                     # head top on the portrait canvas
HEAD_BASE = HEAD_TOP + 142                                  # landscape behind-word baseline (word top just above the head)
SHIRT_BASE = HEAD_TOP + 567

COND = ImageFont.truetype(os.path.join(SKILL, "fonts/Heathergreen.otf"), 1000)
SERIF = ImageFont.truetype(os.path.join(SKILL, "fonts/InstrumentSerif-Italic.ttf"), 1000)
def cw(t, size, sx=0.96): return COND.getlength(t) * size / 1000 * sx
def sw(t, size): return SERIF.getlength(t) * size / 1000

ORANGE = "rgb(238,77,30)"
L, SFX, BR = [], [], []
def sfx(clip, frame, role="hit"): SFX.append({"clip": clip, "frame": frame, "role": role})

# ---------------------------------------------------------------- devices (template grammar)
CX, CB, LEAD, CMAX = (40, 130, 107, 640) if PORTRAIT else (50, 220, 107, 410)   # condensed captions (portrait: centred above the head)
def centre_lines(words, size, sx=0.96):
    """portrait: put each caption line's first word at the x that centres the whole line."""
    if not PORTRAIT: return
    for ln in sorted({w["line"] for w in words}):
        ws = [w for w in words if w["line"] == ln]
        width = cw(" ".join(w["w"] for w in ws), size, sx)
        ws[0]["x"] = round((LW - width) / 2, 1)
def cond(lines, until, size=132):
    """lines: lists of word indices; words pop on their spoken frame; the group clears at `until`."""
    longest = max(cw(" ".join(txt(i) for i in ln if i not in HIDE), size) for ln in lines)
    if longest > CMAX: size = round(size * CMAX / longest, 1)
    words = [{"w": txt(i), "f": f(i), "line": li, "until": until} for li, ln in enumerate(lines) for i in ln if i not in HIDE]
    centre_lines(words, size)
    L.append({"type": "words", "from": words[0]["f"], "to": until, "font": "cond", "size": size, "sx": 0.96, "sy": 0.94,
              "x": CX, "base": CB if len(lines) > 1 else CB + LEAD, "lead": LEAD, "space": 12, "words": words})

def payload_box(i, until, size=150, word=None):
    """orange box payload ("myself" / "CIA"): white flash 2 frames, then orange rect + white word."""
    t = word or txt(i).strip(",."); size = min(size, round(CMAX / cw(t, 1), 1)); w = cw(t, size); b = CB + LEAD
    x0 = (LW - w) / 2 if PORTRAIT else CX
    rect = [round(v, 1) for v in (x0 - 0.074 * size, b - 0.744 * size, w + 0.148 * size, 1.04 * size)]
    L.append({"type": "words", "from": f(i) - 2, "to": f(i) - 1, "font": "cond", "size": 10, "x": 0, "base": 0, "lead": 0, "flash": 2,
              "words": [{"w": "", "f": f(i), "box": rect}]})
    L.append({"type": "rect", "from": f(i), "to": until, "color": ORANGE, "rect": rect})
    L.append({"type": "words", "from": f(i), "to": until, "font": "cond", "size": size, "sx": 0.96, "sy": 0.94, "x": round(x0, 1), "base": b, "lead": 0,
              "words": [{"w": t, "f": f(i)}]})
    sfx("09_myself_hit", f(i) - 2)

def serif_line(idx, base, until, size=39.7, boxes="white", x0=CX):
    """serif italic words, each announced by a 2-frame box (white glow box, flat orange, or none)."""
    k = size / 39.7; x = x0; words = []
    b0 = base
    for i in idx:
        t = txt(i); w = sw(t, size)
        if x + w > LW - x0 and words: x, base = x0, base + 45 * k          # wrap inside the frame (portrait lines are narrower)
        wd = {"w": t, "f": f(i), "x": round(x, 1), "until": until}
        if base != b0: wd["base"] = base
        if boxes: wd["box"] = [round(x - 2, 1), round(base - 28.5 * k, 1), round(w + 4, 1), round(31 * k, 1)]
        words.append(wd); x += w + 10 * k
    base = b0
    lay = {"type": "words", "from": words[0]["f"] - 2, "to": until, "font": "serif", "size": size, "x": x0, "base": base, "lead": 0, "words": words}
    if boxes: lay["flash"] = 2
    if boxes == "orange": lay["boxColor"] = ORANGE
    L.append(lay)

def behind(i, until, size=270, color=None, word=None, base=HEAD_BASE, stroke=0, cx=HEAD_CX, clip="21_recon_impact"):
    """big word behind the speaker's head (matte), centred on the head."""
    t = word or txt(i).strip(",.?"); sx = 0.9
    if PORTRAIT: base, cx, size = HEAD_TOP_P + 85, LW / 2, min(size * 1.1, round(680 / cw(t, 1, sx), 1))   # most of the word shows above the head
    w = cw(t, size, sx); x = max(20, min(LW - 20 - w, cx - w / 2))
    lay = {"type": "words", "from": f(i), "to": until, "font": "cond", "size": size, "sx": sx, "sy": 0.94, "x": round(x, 1), "base": base, "lead": 0,
           "behind": True, "matte": [0, 255], "words": [{"w": t, "f": f(i), "until": until}]}
    if color: lay["color"] = color
    if stroke: lay["stroke"] = stroke
    L.append(lay); sfx(clip, f(i))

def shirt(i, until, size=190, color=ORANGE, word=None, base=SHIRT_BASE, cx=HEAD_CX + 45, clip="21_recon_impact"):
    """orange payload on the speaker's white shirt (drawn over him, low and centred on the body), never on his head."""
    t = word or txt(i).strip(",.?"); sx = 0.9
    if PORTRAIT: base, cx = HEAD_TOP_P + 670, LW / 2
    size = min(size, round(560 / cw(t, 1, sx), 1)); w = cw(t, size, sx)
    L.append({"type": "words", "from": f(i), "to": until, "font": "cond", "size": size, "sx": sx, "sy": 0.94, "x": round(cx - w / 2, 1), "base": base,
              "lead": 0, "color": color, "words": [{"w": t, "f": f(i), "until": until}]})
    sfx(clip, f(i))

def negative(frames): L.append({"type": "invert", "from": min(frames), "to": max(frames), "frames": frames}); sfx("10_negative_strobe", min(frames))
def flashcut(frame): L.append({"type": "flashcut", "from": frame, "to": frame, "frames": [frame], "params": [2, 30, 24]}); sfx("13_flash_aerial", frame)
def burn(frame): L.append({"type": "burn", "from": frame, "to": frame + 5, "start": frame}); sfx("19_burn_whoosh_b", frame, "whoosh")
def blockwipe(frame):
    L.append({"type": "blockwipe", "from": frame - 1, "to": frame + 9, "start": frame}); sfx("14_blockwipe_hit", frame - 1); sfx("15_blockwipe_tick", frame + 3, "tick")


# B-roll stills (assets/broll/<img>.jpg) drawn right over the footage and under every caption.
# mode: full (B&W cover + push-in; dim, flash, zoom) | framed (print on a blurred copy; frame) | collage (items) | torn (orange torn paper)
FR_A, FR_B, FR_C = ([70, 330, 578, 640], [70, 340, 578, 560], [70, 330, 578, 640]) if PORTRAIT else \
                   ([560, 110, 640, 470], [600, 130, 600, 420], [600, 120, 600, 450])
COL = [[60, 300, 600, 390], [100, 720, 560, 360], [150, 1000, 440, 230]] if PORTRAIT else \
      [[560, 70, 470, 300], [760, 330, 430, 290], [430, 380, 330, 300]]
def photo(img, a, b, mode="full", clip="13_flash_aerial", **k):
    BR.append({"type": "photo", "from": a, "to": b, "img": f"broll/{img}.jpg", "mode": mode, **k})
    if clip: sfx(clip, a)

# ---------------------------------------------------------------- the edit for this video
exec(open(os.path.join(P, "beats.py"), encoding="utf-8").read())

# ---------------------------------------------------------------- ending (every video): caption fades with the footage, end card
L[-1]["fade"] = [FOOT - 12, FOOT - 1]
L.append({"type": "fadeblack", "from": FOOT - 12, "to": END - 1, "start": FOOT - 12, "end": FOOT})
EY = Y(0, 279)                                             # portrait: the card sits at the frame's vertical centre
EC = META.get("endcard", ["Hugo’s Audio & Visuals Hub", "Follow for More"])
L.append({"type": "endcard", "from": FOOT + 2, "to": END - 1, "x": LW / 2, "glitch": [FOOT + 4 + k for k in range(8)],
          "same": {str(FOOT + 5): FOOT + 4, str(FOOT + 11): FOOT + 10}, "band": [300 + EY, 440 + EY],
          "lines": [{"t": EC[0], "size": Y(51, 46), "base": 365 + EY}] + ([{"t": EC[1], "size": 38, "base": 417 + EY}] if len(EC) > 1 else [])})
sfx("22_endcard_impact", FOOT + 2, "tail")
L[:0] = BR                                                  # B-roll under the captions

# slow camera over footage + captions: alternate push-in / pull-out every ~3.5 s with a matching pan; the top edge stays at 2-6 px
# so tall words above the head never crop. Off while a photo, the fade or the end card is up. Keys [frame, zoom, focus x, focus y].
CAM = []
for k, fr in enumerate(range(0, FOOT, 84)):
    z = 1.10 if k % 2 else 1.03
    if PORTRAIT: CAM.append([fr, z, LW / 2 + (12 if k % 2 else -12), round(LH / 2 / z + (6 if k % 2 else 2), 1)])
    else: CAM.append([fr, z, round(20 + 638 / z, 1), round(359 / z + (6 if k % 2 else 2), 1)])

TLD = {"fps": FPS, "frames": END, "camera": CAM, "layers": L}
if PORTRAIT: TLD.update(size=[LW, LH], plate=PLATE_V)
SUF = "_v" if PORTRAIT else ""
open(os.path.join(P, f"timeline{SUF}.js"), "w", encoding="utf-8").write("window.TIMELINE = " + json.dumps(TLD, indent=1) + ";\n")
json.dump(SFX, open(os.path.join(P, f"sfx_plan{SUF}.json"), "w"), indent=1)
print(len(L), "layers;", len(SFX), "sounds; frames", END, "portrait" if PORTRAIT else "landscape")
