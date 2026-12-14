"""Sound effects from the user's SFX folder, placed on the reel's transitions and chosen words.

    python -I sfx.py "<project dir>" --list                        # what the folder holds right now
    python -I sfx.py "<project dir>" [--accent "4.18=money" ...] [--reset] [--library "<folder>"]

The folder (assets/sfx_library.json -> "folder") is re-scanned on every run, so added, renamed or deleted
files are picked up. Each run:
  1. measures the speaker's level from plan.json's spine,
  2. trims the needed sounds (leading silence off, short fade) into <project>/sfx/ and measures them,
  3. sets every gain so the sound sits well under the voice (peak 18 dB and average 14 dB below, by default),
  4. rewrites plan.json "sfx": one transition sound per motion transition (zoom-soft and defocus get none),
     whose peak lands on the change, plus the accents (kept from the plan, or added with --accent).

--accent "T=slug"       source seconds T where the sound starts (put it on the spoken word); slug from the
                         library's "accents" (see --list). "T=slug:-3" trims that one by 3 dB.
--reset                  drop accents already in the plan before adding the new ones.
Originals in the folder are never modified.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "assets", "sfx_library.json")
AUDIO = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".aif", ".aiff")
SR = 48000
MOTIONS = ("zoom-soft", "zoom", "slide-left", "slide-right", "slide-up", "slide-down", "slide", "morph", "defocus", "cut")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "_", os.path.splitext(name)[0].lower()).strip("_")


def decode(path, sr=SR, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if t is not None:
        cmd += ["-t", f"{t:.3f}"]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)


def db(v):
    return float(20 * np.log10(v + 1e-12))


def voice_level(plan, plan_dir):
    sp = plan["spine"]
    src = sp["src"] if os.path.isabs(sp["src"]) else os.path.join(plan_dir, sp["src"])
    keep = sp.get("keep") or [[0, None]]
    parts = [decode(src, 16000, a, (b - a) if b is not None else None) for a, b in keep]
    x = np.concatenate(parts)
    return db(np.abs(x).max()), db(np.sqrt((x ** 2).mean()))


def scan(folder):
    if not os.path.isdir(folder):
        sys.exit(f"SFX folder not found: {folder}")
    return {fn.lower(): os.path.join(folder, fn) for fn in os.listdir(folder) if fn.lower().endswith(AUDIO)}


def prepare(path, out_dir, slug, cache):
    """trimmed copy in out_dir/slug.wav + measurements (cached by source size and mtime)"""
    st = os.stat(path)
    key = f"{os.path.basename(path)}|{st.st_size}|{int(st.st_mtime)}"
    out = os.path.join(out_dir, slug + ".wav")
    if cache.get(slug, {}).get("key") == key and os.path.exists(out):
        return cache[slug]
    x = decode(path)
    win = SR // 100
    n = max(1, len(x) // win)
    env = np.sqrt((np.pad(x, (0, max(0, n * win - len(x))))[: n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
    pk = env.max()
    onset = int(np.argmax(env > pk * 0.1)) * win / SR
    peak_t = int(np.argmax(env)) * win / SR
    start = max(0.0, onset - 0.02)
    dur = len(x) / SR - start
    fade = min(0.25, dur * 0.3)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", path, "-ac", "2", "-ar", str(SR),
                    "-af", f"afade=t=out:st={max(0, dur - fade):.3f}:d={fade:.3f}", out], check=True)
    seg = x[int(start * SR):]
    info = {"key": key, "file": f"sfx/{slug}.wav", "source": os.path.basename(path), "onset": round(onset - start, 3),
            "peak": round(peak_t - start, 3), "dur": round(dur, 3), "max_db": round(db(np.abs(seg).max()), 1),
            "mean_db": round(db(np.sqrt((seg ** 2).mean())), 1)}
    cache[slug] = info
    return info


def out_time(plan, t):
    acc = 0.0
    for a, b in plan["spine"].get("keep") or []:
        if t < a:
            return acc
        if t <= b:
            return acc + t - a
        acc += b - a
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--library", help="SFX folder (default: assets/sfx_library.json folder)")
    ap.add_argument("--accent", action="append", default=[], help='"T=slug" or "T=slug:-3"')
    ap.add_argument("--reset", action="store_true", help="drop accents already in the plan")
    ap.add_argument("--list", action="store_true", help="show what the folder holds and how roles resolve")
    ap.add_argument("--gain", type=float, default=None,
                    help="fixed clip volume in dB for every sound (e.g. -25); kept in plan.json as sfx_gain_db. "
                         "A sound the under-voice rule wants quieter still gets the quieter value.")
    a = ap.parse_args()

    lib = json.load(open(LIB, encoding="utf-8"))
    folder = a.library or lib["folder"]
    files = scan(folder)
    accents = lib.get("accents", {})

    def pick(names):
        for nm in names:
            if nm.lower() in files:
                return files[nm.lower()]
        return None

    if a.list:
        print(f"folder: {folder}  ({len(files)} sounds)")
        for role, names in lib["transitions"].items():
            p = pick(names)
            print(f"  transition {role:13s} -> {os.path.basename(p) if p else '(none)'}")
        known = set()
        for slug, ac in accents.items():
            ok = ac["file"].lower() in files
            known.add(ac["file"].lower())
            print(f"  accent {slug:12s} {'ok     ' if ok else 'MISSING'} {ac['file']:22s} {ac.get('use', '')}")
        for names in lib["transitions"].values():
            known.update(n.lower() for n in names)
        new = sorted(fn for fn in files if fn not in known)
        if new:
            print("  NEW in folder (not in the library yet; add them to assets/sfx_library.json):")
            for fn in new:
                print("    " + os.path.basename(files[fn]))
        return

    proj = os.path.abspath(a.project)
    plan_path = os.path.join(proj, "plan.json")
    plan = json.load(open(plan_path, encoding="utf-8"))
    out_dir = os.path.join(proj, "sfx")
    os.makedirs(out_dir, exist_ok=True)
    cache_path = os.path.join(out_dir, "sfx_info.json")
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}

    vpk, vmean = voice_level(plan, proj)
    under = lib.get("under_voice_db", {"peak": 18, "mean": 14})
    peak_t, mean_t = vpk - under["peak"], vmean - under["mean"]
    if a.gain is not None:
        plan["sfx_gain_db"] = a.gain
    fixed = plan.get("sfx_gain_db")

    def gain(info, trim=0.0):
        g = min(peak_t - info["max_db"], mean_t - info["mean_db"])
        if fixed is not None:
            g = min(g, float(fixed))
        return round(g + trim, 1)

    sfx = []
    # transitions
    shots = plan.get("shots", [])
    for i in range(1, len(shots)):
        s, prev = shots[i], shots[i - 1]
        parts = str(s.get("trans") or "zoom-soft").split("+")
        motion = next((x for x in parts if x in MOTIONS), "zoom-soft")
        role = motion
        if motion.startswith("slide"):
            role = "slide_design" if s.get("kind") == "design" and prev.get("kind") == "design" else "slide"
        path = pick(lib["transitions"].get(role, []))
        if not path:
            continue
        slug = slugify(os.path.basename(path))
        info = prepare(path, out_dir, slug, cache)
        e = {"t": round(float(s["t0"]) - info["peak"], 3), "src": info["file"], "gain_db": gain(info),
             "note": f"{motion} -> shot {i + 1}", "auto": True}
        if s.get("time") == "output":
            e["time"] = "output"
        sfx.append(e)

    # accents kept from the plan
    if not a.reset:
        for e in plan.get("sfx", []):
            if e.get("auto"):
                continue
            slug = e.get("lib")
            if slug and slug in accents:
                path = files.get(accents[slug]["file"].lower())
                if not path:
                    print(f"  dropped accent '{slug}' at {e['t']}: {accents[slug]['file']} is no longer in the folder")
                    continue
                info = prepare(path, out_dir, slug, cache)
                e = dict(e, src=info["file"], gain_db=gain(info, float(e.get("trim_db", 0))))
            elif not os.path.exists(os.path.join(proj, e["src"])):
                print(f"  dropped sound at {e['t']}: {e['src']} not found")
                continue
            sfx.append(e)
    # new accents
    for spec in a.accent:
        m = re.match(r"^\s*([\d.]+)\s*=\s*([\w-]+)\s*(?::\s*([+-]?[\d.]+))?\s*$", spec)
        if not m:
            sys.exit(f'bad --accent "{spec}" (use "T=slug" or "T=slug:-3")')
        t, slug, trim = float(m.group(1)), m.group(2), float(m.group(3) or 0)
        if slug not in accents:
            sys.exit(f"unknown accent '{slug}'. Options: {', '.join(accents)}")
        path = files.get(accents[slug]["file"].lower())
        if not path:
            print(f"  skipped accent '{slug}': {accents[slug]['file']} is not in the folder")
            continue
        info = prepare(path, out_dir, slug, cache)
        e = {"t": round(t - info["onset"], 3), "src": info["file"], "gain_db": gain(info, trim), "note": slug, "lib": slug}
        if trim:
            e["trim_db"] = trim
        sfx.append(e)

    plan["sfx"] = sorted(sfx, key=lambda e: e["t"])
    json.dump(plan, open(plan_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(cache, open(cache_path, "w", encoding="utf-8"), indent=1)
    print(f"voice: peak {vpk:.1f} dBFS, average {vmean:.1f} dBFS -> sounds peak at most {peak_t:.1f}, average at most {mean_t:.1f}"
          + (f"; clip volume fixed at {fixed} dB" if fixed is not None else ""))
    print(f"{'out s':>6s}  {'sound':24s} {'gain':>6s}  note")
    for e in plan["sfx"]:
        to = float(e["t"]) if e.get("time") == "output" else out_time(plan, float(e["t"]))
        src = next((v["source"] for v in cache.values() if v.get("file") == e["src"]), os.path.basename(e["src"]))
        print(f"{to:6.2f}  {src:24s} {e['gain_db']:6.1f}  {e.get('note', '')}")
    print(f"{len(plan['sfx'])} sounds")


if __name__ == "__main__":
    main()
