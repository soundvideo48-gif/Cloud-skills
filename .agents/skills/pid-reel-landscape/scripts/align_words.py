"""Snap transcript word times to the audio with CTC forced alignment (wav2vec2 base 960h, cached locally; offline).
Usage: python -I tools/align_words.py <transcript.json> <audio.wav>
Keeps the Whisper version as <transcript>_whisper.json (once) and rewrites s/e of every word in place.
Words the aligner cannot place (no letters) keep their Whisper times."""
import sys, os, json, shutil, re, torch, torchaudio, numpy as np, soundfile as sf
tp, ap = sys.argv[1], sys.argv[2]
bak = tp.replace(".json", "_whisper.json")
if not os.path.exists(bak): shutil.copy(tp, bak)
D = json.load(open(bak, encoding="utf-8")); W = D.get("words") or [x for s in D["segments"] for x in s["words"]]
B = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
model = B.get_model().eval(); labels = B.get_labels(); idx = {c: i for i, c in enumerate(labels)}
y, sr = sf.read(ap, always_2d=True); y = torch.tensor(y.mean(1), dtype=torch.float32)[None]
y = torchaudio.functional.resample(y, sr, B.sample_rate)
with torch.inference_mode():
    em, _ = model(y)
em = torch.log_softmax(em, -1)
ratio = y.shape[1] / em.shape[1] / B.sample_rate          # seconds per emission frame
clean = [re.sub(r"[^A-Z']", "", w["w"].upper()) for w in W]
tokens, owner = [], []
for k, c in enumerate(clean):
    for ch in c:
        if ch in idx: tokens.append(idx[ch]); owner.append(k)
ali, _ = torchaudio.functional.forced_align(em, torch.tensor([tokens], dtype=torch.int32), blank=0)
ali = ali[0].numpy()
# token spans: a new span starts on each non-blank frame that follows a blank or a different label
spans = []
for fi, lab in enumerate(ali):
    if lab == 0: continue
    if fi == 0 or ali[fi - 1] != lab: spans.append([fi, fi])
    else: spans[-1][1] = fi
spans = spans[:len(tokens)]
starts, ends = {}, {}
for (a, b), k in zip(spans, owner):
    starts.setdefault(k, a); ends[k] = b
moved = []
for k, w in enumerate(W):
    if k in starts:
        s, e = round(starts[k] * ratio, 3), round((ends[k] + 1) * ratio, 3)
        moved.append(s - w["s"]); w["s"], w["e"] = s, max(e, s + 0.04)
json.dump(D, open(tp, "w", encoding="utf-8"), indent=1)
m = np.array(moved); print(f"aligned {len(m)}/{len(W)} words; spans {len(spans)}/{len(tokens)}; shift vs whisper: mean {m.mean()*1000:+.0f} ms, |max| {np.abs(m).max()*1000:.0f} ms, >80 ms: {(np.abs(m) > 0.08).sum()}")
