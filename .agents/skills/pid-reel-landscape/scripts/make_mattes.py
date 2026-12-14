"""Person mattes for the words that sit behind the speaker's head (dark studio background).
Usage: python -I make_mattes.py <project> [thr=18]
Reads <project>/timeline.js, finds every "behind" words layer, and for each of its frames writes <project>/mattes/NNNN.png
(white = person) from <project>/plates/NNNN.jpg: luma > thr, small specks opened away, gaps at glasses/hair closed with a
41 px ellipse, holes filled, edge softened. Frames that already have a matte newer than timeline.js are skipped.
thr 18 suits a near-black background (background luma <= 12, darkest hair ~ 20+); raise it if the matte grabs background noise,
lower it if dark hair drops out. Check one matte by eye before rendering."""
import sys, os, json, numpy as np, cv2
from PIL import Image
P = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 18
TL = json.loads(open(os.path.join(P, "timeline.js"), encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
frames = sorted({n for L in TL["layers"] if L.get("behind") for n in range(L["from"], L["to"] + 1)})
od = os.path.join(P, "mattes"); os.makedirs(od, exist_ok=True)
t_tl = os.path.getmtime(os.path.join(P, "timeline.js")); made = 0
for n in frames:
    out = os.path.join(od, f"{n + 1:04d}.png")
    if os.path.exists(out) and os.path.getmtime(out) > t_tl: continue
    im = np.asarray(Image.open(os.path.join(P, "plates", f"{n + 1:04d}.jpg")).convert("L"), np.float32)
    h, w = im.shape; k = max(3, int(round(41 * w / 1920)) | 1)
    m = (cv2.GaussianBlur(im, (3, 3), 0) > thr).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    ff = m.copy(); mask = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, mask, (0, 0), 1); m = m | (1 - ff)   # fill holes
    Image.fromarray(cv2.GaussianBlur(m.astype(np.float32) * 255, (5, 5), 0).astype(np.uint8)).save(out); made += 1
print(f"mattes: {made} made, {len(frames) - made} kept, {len(frames)} behind-word frames")
