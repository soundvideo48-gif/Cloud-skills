#!/usr/bin/env python3
"""Word-level transcript of a raw video with faster-whisper.

usage: python transcribe.py RAW_VIDEO OUT_DIR [--model large-v3-turbo] [--device cpu] [--lang en] [--allow-download]
writes OUT_DIR/transcript.json  {"source","duration","words":[{"w","s","e","p"}]}
       OUT_DIR/transcript.md    readable, timestamped lines (for reviewing names/spellings)
"""
import os, sys, json, re, argparse, subprocess
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_audio(path):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    if not pcm:
        raise SystemExit(f"Could not read audio from {path}")
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0


def clean(words):
    """merge Whisper's split tokens: '$100' ',000' -> '$100,000', '80' '%' -> '80%', 'so' '-called' -> 'so-called'"""
    out = []
    for w in words:
        t = w["w"].strip()
        if not t:
            continue
        if out and re.match(r"^[,%\-]|^'s$", t) and not re.match(r"^-\s", t):
            out[-1]["w"] += t
            out[-1]["e"] = w["e"]
            continue
        out.append(dict(w, w=t))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out_dir")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--allow-download", action="store_true", help="let faster-whisper download the model if missing")
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    os.makedirs(a.out_dir, exist_ok=True)
    try:
        model = WhisperModel(a.model, device=a.device, compute_type="int8" if a.device == "cpu" else "float16",
                             cpu_threads=os.cpu_count() or 4, local_files_only=not a.allow_download)
    except Exception as e:
        print(f"MODEL_MISSING: could not load '{a.model}' from the local cache ({e}).\n"
              f"Ask the user before re-running with --allow-download (downloads ~0.8-1.6 GB), "
              f"or pick a cached model with --model (e.g. small, base.en).")
        sys.exit(3)
    audio = load_audio(a.video)
    dur = len(audio) / 16000.0
    segs, info = model.transcribe(audio, word_timestamps=True, language=a.lang, vad_filter=False,
                                  condition_on_previous_text=False)
    words = []
    for s in segs:
        for w in (s.words or []):
            words.append({"w": w.word, "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)})
    words = clean(words)
    json.dump({"source": os.path.abspath(a.video), "duration": round(dur, 3), "words": words},
              open(os.path.join(a.out_dir, "transcript.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # readable version
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        gap = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 9
        if re.search(r"[.?!]$", w["w"]) or gap > 0.6 or len(cur) >= 14:
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    md = [f"# Transcript: {os.path.basename(a.video)}", "", f"Duration {dur:.1f} s, {len(words)} words. "
          "Low-confidence words are marked with (?).", ""]
    for ln in lines:
        md.append(f"**{ln[0]['s']:6.2f}** " + " ".join(w["w"] + ("(?)" if w["p"] < 0.5 else "") for w in ln) + "  ")
    open(os.path.join(a.out_dir, "transcript.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"transcribed {dur:.1f}s -> {len(words)} words -> {a.out_dir}")


if __name__ == "__main__":
    main()
