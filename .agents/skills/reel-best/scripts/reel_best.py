"""reel-best driver: the IGNITE "Short 10" look on top of the reel-short engine.

  python -I reel_best.py draft <video> [<video> ...] [--preset golden-wide]
        transcribe (if needed) + plan.py + Short-10 settings + caption clean-up;
        writes <proj>/plan_draft.json, draft.md, spec.json (skeleton)
  python -I reel_best.py build <proj or video> [...]
        applies <proj>/spec.json (cuts, word fixes, payloads, illustrated scenes, one-picture collages) -> plan.json
  python -I reel_best.py motifs           list illustration motif names
Then render with reel-short:  python -I <reel-short>/scripts/render.py <proj>/plan.json [--storyboard]
Spec format: references/spec.md
"""
import csv, glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = next(
    (p for p in [
        os.path.abspath(os.path.join(HERE, "..", "..", "reel-short", "scripts")),
        os.path.join(os.path.expanduser("~"), ".gemini", "config", "skills", "reel-short", "scripts"),
        os.path.join(os.path.expanduser("~"), ".claude", "skills", "reel-short", "scripts"),
    ] if os.path.isdir(p)),
    os.path.abspath(os.path.join(HERE, "..", "..", "reel-short", "scripts")),
)
ILL = os.path.join(HERE, "illustrations")
CACHE = os.path.join(os.path.dirname(HERE), "cache")          # cache/svg, cache/png (rendered on demand)
BASH = shutil.which("bash") or (r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else "/bin/bash")


def proj_of(arg):
    arg = os.path.abspath(arg)
    if os.path.isdir(arg):
        return None, arg
    return arg, arg[:-4] + "_reel"


# ----------------------------------------------------------------------------- captions (from IGNITE reel_batch)
FILLER = [("you", "know"), ("look",), ("yeah",), ("of", "course"), ("and", "of", "course"), ("because", "of", "course"),
          ("you", "know", "that"), ("okay",), ("so",), ("eh",)]
WEAK = set("course day way thing things talking between you'll leave look lot kind sort".split())
BAD_END = set("the a an of to and your his her their my our will be is was that for with".split())


def lex_names():
    lex = json.load(open(os.path.join(os.path.dirname(SK), "assets", "broll_names.json"), encoding="utf-8"))
    out = set()
    for g in ("people", "places"):
        for k, v in lex[g].items():
            if v.get("default", True):
                out |= {k.lower()} | {x.lower() for x in v.get("alias", [])}
    return out


def edit_captions(plan, names):
    sys.path.insert(0, SK)
    import plan as P
    caps = plan["captions"]
    extra = {round(c["words"][0]["t"], 2): {k: v for k, v in c.items() if k != "words"} for c in caps if c.get("words")}
    phr = [[{k: w[k] for k in ("w", "t", "e")} for w in c["words"]] for c in caps if c.get("words")]
    key = lambda p: tuple(P.norm(w["w"]) for w in p)
    isname = lambda w: P.norm(w["w"]).rstrip("'s") in names and w["w"][:1].isupper()
    i = 0
    while i < len(phr):                       # filler-only phrases merge into a neighbour
        if key(phr[i]) in FILLER and len(phr) > 1:
            if i + 1 < len(phr) and len(phr[i]) + len(phr[i + 1]) <= 7:
                phr[i + 1] = phr[i] + phr[i + 1]; del phr[i]; continue
            if i > 0 and len(phr[i - 1]) + len(phr[i]) <= 7:
                phr[i - 1] += phr[i]; del phr[i]; continue
        i += 1
    out = []                                  # two names in one phrase -> split
    for p in phr:
        idx = [j for j, w in enumerate(p) if isname(w)]
        if len(idx) >= 2:
            cut = idx[1] - 1 if idx[1] - 1 > idx[0] and P.norm(p[idx[1] - 1]["w"]) in ("and", "or") else idx[1]
            out += [p[:cut], p[cut:]]
        else:
            out.append(p)
    phr = [p for p in out if p]
    for i in range(len(phr) - 1):             # never end a phrase on a function word
        while len(phr[i]) > 1 and P.norm(phr[i][-1]["w"]) in BAD_END and len(phr[i + 1]) < 7 \
                and phr[i + 1][0]["t"] - phr[i][-1]["e"] < 0.35:
            phr[i + 1].insert(0, phr[i].pop())
    new = []
    for p in phr:                             # payloads + layout
        sc = []
        for j, w in enumerate(p):
            s = P.score(w, j, p, set(), j == 0)
            if isname(w): s += 10
            if P.norm(w["w"]) in WEAK: s = min(s, 1.0)
            sc.append(s)
        best = max(range(len(p)), key=lambda j: (sc[j], j))
        emph = best if sc[best] >= 1.6 else None
        cw = []
        for j, w in enumerate(p):
            it = dict(w); it["w"] = it["w"].rstrip(",;:.") or it["w"]
            if j == emph:
                it["role"] = "emph"
                if P.NUM.search(w["w"]) and re.search(r"\d{2,}", w["w"]): it["count"] = True
            elif emph is not None and j < emph <= 3:
                it["role"] = "caps"
            cw.append(it)
        runs, cur = [], []
        for j in range(len(p)):
            if j == emph:
                if cur: runs.append(cur)
                cur = []
            else:
                cur.append(j)
        if cur: runs.append(cur)
        for r in runs:
            if len(r) > 5: cw[r[(len(r) + 1) // 2]]["br"] = True
        c = dict(extra.get(round(p[0]["t"], 2), {})); c["words"] = cw
        new.append(c)
    new[-1]["words"][-1]["w"] = new[-1]["words"][-1]["w"].rstrip(".!?")
    new[-1]["words"][-1]["dots"] = True
    plan["captions"] = new


def baked_cuts(video, plan):
    """jump cuts already in the clip: from a *_frames.csv beside it (IGNITE cut sheets), else plan.py's A-roll splits"""
    f = glob.glob(os.path.join(os.path.dirname(video), "*_frames.csv"))
    if f:
        rows = list(csv.DictReader(open(f[0], encoding="utf-8-sig")))
        cuts, prev = [], None
        for r in rows:
            sf = int(r["source frame #"])
            if prev is not None and sf != prev + 1:
                cuts.append(round(int(r["frame #"]) / 25.0, 3))
            prev = sf
        return cuts
    return sorted({s["t0"] for s in plan["shots"] if s["kind"] == "aroll" and s["t0"] > 0})


def fmt(c):
    return " ".join(f"**{w['w']}**" if w.get("role") == "emph" else (w["w"].upper() if w.get("role") == "caps" else w["w"])
                    for w in c["words"])


def cmd_draft(args):
    preset = "golden-wide"
    if "--preset" in args:
        i = args.index("--preset"); preset = args[i + 1]; del args[i:i + 2]
    names = lex_names()
    for a in args:
        video, proj = proj_of(a)
        if not os.path.exists(os.path.join(proj, "transcript.json")):
            subprocess.run([sys.executable, "-I", os.path.join(SK, "transcribe.py"), video, proj, "--model", "large-v3-turbo"], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(SK, "plan.py"), proj, "--video", video, "--preset", preset],
                       check=True, capture_output=True)
        p = os.path.join(proj, "plan.json")
        P = json.load(open(p, encoding="utf-8"))
        P.update(nametag=None, sfx=[], gradient={"start": 0.45, "strength": 0.95}, text_shade=0.55)
        P.pop("music", None)
        P["_baked_cuts"] = baked_cuts(video, P)
        edit_captions(P, names)
        json.dump(P, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(P, open(os.path.join(proj, "plan_draft.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        md = [f"# keep={P['spine']['keep']}", f"cuts={P['_baked_cuts']}", ""]
        md += [f"{c['words'][0]['t']:6.2f}-{c['words'][-1]['e']:6.2f}  {fmt(c)}" for c in P["captions"]]
        open(os.path.join(proj, "draft.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        sp = os.path.join(proj, "spec.json")
        if not os.path.exists(sp):
            json.dump({"hook_t1": P["hook"]["t1"], "cut": [], "fix": [], "emph": {}, "scenes": [], "collages": []},
                      open(sp, "w", encoding="utf-8"), indent=1)
        print(os.path.basename(proj), f"{sum(b - a for a, b in P['spine']['keep']):.1f}s", len(P["captions"]), "phrases ->",
              os.path.join(proj, "draft.md"))


# ----------------------------------------------------------------------------- build
def subtract(keep, cuts):
    out = []
    for a, b in keep:
        segs = [[a, b]]
        for x, y in cuts:
            nxt = []
            for s, e in segs:
                if y <= s or x >= e:
                    nxt.append([s, e])
                else:
                    if x > s + 0.05: nxt.append([s, round(x, 3)])
                    if y < e - 0.05: nxt.append([round(y, 3), e])
            segs = nxt
        out += segs
    return out


def labs(name, top, bottom):
    return [dict(text=top, x=.06, y=.045, align="left", size=22, font="mono", color="muted", caps=True, tracking=.12),
            dict(text=name, x=.07, y=.105, align="left", size=104 if len(name) < 14 else 84, font="script", color="accent", **{"in": .2}),
            dict(text=bottom, x=.94, y=.965, align="right", size=22, font="mono", color="muted", caps=True, tracking=.12)]


def motif_png(names):
    """make sure cache/png/<motif>.png exists for every motif (SVG from library.py, PNG via headless Edge)"""
    need = [n for n in names if not os.path.exists(os.path.join(CACHE, "png", n + ".png"))]
    if need:
        subprocess.run([sys.executable, "-I", os.path.join(ILL, "library.py"), os.path.join(CACHE, "svg")] + need, check=True)
        subprocess.run([BASH, os.path.join(ILL, "render_png.sh").replace("\\", "/"), CACHE.replace("\\", "/")] + need, check=True)
    miss = [n for n in names if not os.path.exists(os.path.join(CACHE, "png", n + ".png"))]
    if miss:
        sys.exit(f"illustration render failed: {miss}")


def cmd_build(args):
    for a in args:
        video, proj = proj_of(a)
        S = json.load(open(os.path.join(proj, "spec.json"), encoding="utf-8"))
        P = json.load(open(os.path.join(proj, "plan_draft.json"), encoding="utf-8"))
        keep = subtract(P["spine"]["keep"], S.get("cut", []))
        P["spine"]["keep"] = keep
        inkeep = lambda t: any(x - .02 <= t <= y + .02 for x, y in keep)
        caps = []
        for c in P["captions"]:
            c["words"] = [w for w in c["words"] if inkeep((w["t"] + w["e"]) / 2)]
            if c["words"]: caps.append(c)
        for t, word in S.get("emph", {}).items():           # re-pick payloads
            c = min(caps, key=lambda c: abs(c["words"][0]["t"] - float(t)))
            ws = c["words"]
            j = next(i for i, w in enumerate(ws) if w["w"].lower().strip("'s") == word.lower() or w["w"].lower() == word.lower())
            for i, w in enumerate(ws):
                w.pop("role", None); w.pop("br", None)
                if i == j: w["role"] = "emph"
                elif j <= 3 and i < j: w["role"] = "caps"
            for run in (list(range(0, j)), list(range(j + 1, len(ws)))):
                if len(run) > 5: ws[run[(len(run) + 1) // 2]]["br"] = True
        for c in caps:
            for w in c["words"]: w.pop("dots", None)
        allw = [w for c in caps for w in c["words"]]
        for t, old, new in S.get("fix", []):                 # on-screen word fixes ("" drops the word)
            cand = [w for w in allw if re.sub(r"[^\w']", "", w["w"]).lower() == old.lower()]
            if not cand:
                print("  fix: no word", old); continue
            w = min(cand, key=lambda w: abs(w["t"] - t))
            if new:
                w["w"] = new
            else:
                for c in caps:
                    if w in c["words"]:
                        j = c["words"].index(w)
                        if j: c["words"][j - 1]["e"] = w["e"]
                        role = w.get("role"); c["words"].remove(w)
                        if role == "emph" and c["words"]: c["words"][max(0, j - 1)]["role"] = "emph"
        caps = [c for c in caps if c["words"]]
        caps[-1]["words"][-1]["w"] = caps[-1]["words"][-1]["w"].rstrip(".!?,")
        caps[-1]["words"][-1]["dots"] = True
        CAPW = lex_names() | {"god", "jesus", "christ", "satan", "adam", "eve", "lord", "bible", "genesis", "romans", "corinthians"}
        for c in caps:
            for w in c["words"]:
                core = re.sub(r"[^\w]", "", w["w"].lower())
                if core in ("i", "im") or core.rstrip("s") in CAPW or core in CAPW:
                    w["w"] = w["w"][:1].upper() + w["w"][1:]
                    if w.get("role") == "emph" and core not in ("i", "im"):
                        w["keep_case"] = True   # user: names, God, Jesus stay capitalised even in the lowercase payload font
        allw = [w for c in caps for w in c["words"]]
        P["captions"] = caps
        P["hook"]["t0"] = keep[0][0]
        P["hook"]["t1"] = S.get("hook_t1", P["hook"]["t1"])
        end = keep[-1][1]
        M = P.setdefault("media", {})
        os.makedirs(os.path.join(proj, "illustrations"), exist_ok=True)
        motif_png(sorted({m for _, _, m in S.get("scenes", [])}))
        D = {}
        starts = [c["words"][0]["t"] - 0.067 for c in caps] + [x for x, y in keep]
        def snap(t):
            b = min(starts, key=lambda x: abs(x - t))
            return round(b, 3) if abs(b - t) <= 0.5 else t
        for t0, t1, motif in S.get("scenes", []):
            t0, t1 = snap(t0), snap(t1)
            shutil.copy(os.path.join(CACHE, "png", motif + ".png"), os.path.join(proj, "illustrations", "il_" + motif + ".png"))
            M["il_" + motif] = "illustrations/il_" + motif + ".png"
            D[(t0, t1)] = dict(kind="design", bg="image:il_" + motif, trans="morph", grain=True, push=.06, text_pos=.2)
        credits = []
        for i, (t, word, dur, src, name, top, bottom, treat, rot, *foc) in enumerate(S.get("collages", [])):
            cand = [w for w in allw if word.lower() in w["w"].lower()]
            if not cand:
                print("  collage: no word", word); continue
            t0 = round(min(cand, key=lambda w: abs(w["t"] - t))["t"] - 0.067, 3); t1 = round(t0 + dur, 3)
            for k in [k for k in D if k[0] < t1 and k[1] > t0]:   # a collage wins over an overlapping scene
                x, y = k; v = D.pop(k)
                if t0 - x > 1.0: D[(x, t0)] = v
                if y - t1 > 1.0: D[(t1, y)] = v
            srcp = src if os.path.isabs(src) else os.path.join(proj, src)
            dst = os.path.join(proj, "broll", "pd", os.path.basename(srcp))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.abspath(srcp) != os.path.abspath(dst): shutil.copy(srcp, dst)
            cf = os.path.join(os.path.dirname(srcp), "credits.txt")
            line = next((l.strip() for l in open(cf, encoding="utf-8") if l.split("|")[0].strip() in
                         (os.path.basename(srcp), os.path.splitext(os.path.basename(srcp))[0])), None) if os.path.exists(cf) else None
            credits.append(f"{name}: {line or os.path.basename(srcp) + ' | (no credit line found)'}")
            M[f"col{i}"] = "broll/pd/" + os.path.basename(srcp)
            fx, fy = (list(foc) + [.5, .5])[:2]
            D[(t0, t1)] = dict(kind="design", bg="black", grain=True, push=.04, text_pos=.85, trans="zoom", collage_name=name,
                               media=[dict(src=f"col{i}", style="photo", box=[.08, .15, .84, .47], rot=rot, treat=treat, anim="rise",
                                           delay=0, border=16, focus_x=fx, focus_y=fy)], labels=labs(name, top, bottom))
        if credits:
            open(os.path.join(proj, "broll_credits.txt"), "w", encoding="utf-8").write(
                "Picture credits. Put any CC BY / CC BY-SA line in the post caption.\n\n" + "\n".join(credits) + "\n")
        cuts = sorted(set(P.get("_baked_cuts", [])) | {x for x, y in keep[1:]})
        segs, t = [], keep[0][0]
        for (x, y), spec in sorted(D.items()):
            if x > t + .05: segs.append((t, x, None))
            segs.append((x, y, spec)); t = y
        if t < end - .05: segs.append((t, end, None))
        shots, z, nd = [], 1.0, 0
        for x, y, spec in segs:
            if spec:
                s = dict(t0=x, t1=y, **spec)
                if not shots: s["trans"] = "defocus"
                shots.append(s); nd += 1; continue
            pts = [x] + [c for c in cuts if x + 0.4 < c < y - 0.4] + [y]
            for i in range(len(pts) - 1):
                if not shots: tr = "defocus"
                elif i == 0 and shots[-1]["kind"] == "design": tr = "slide-left" if nd % 2 else "slide-up"
                else: tr = "zoom-soft"
                shots.append(dict(t0=pts[i], t1=pts[i + 1], kind="aroll", zoom=z, trans=tr))
                z = 1.12 if z == 1.0 else 1.0
        for i in range(1, len(shots)):
            if shots[i]["kind"] == "design" and shots[i - 1]["kind"] == "design" and not shots[i].get("collage_name"):
                shots[i]["trans"] = "slide-up"
        P["shots"] = shots
        chg = [s["t0"] for s in shots if s["trans"] not in ("zoom-soft", "defocus")]
        for i, c in enumerate(caps[:-1]):
            nxt = caps[i + 1]["words"][0]["t"]
            if any(c["words"][-1]["e"] - 0.05 <= x <= nxt + 0.05 for x in chg): c["exit"] = "blur"
            else: c.pop("exit", None)
        def shot(x, y):
            return max(shots, key=lambda s: min(y, s["t1"]) - max(x, s["t0"]))
        for c in caps:
            s = shot(c["words"][0]["t"], c["words"][-1]["e"])
            if s.get("collage_name"): c["pos"] = .85
            elif s["kind"] == "design": c.pop("pos", None)
            else: c["pos"] = .76
        for k in ("_baked_cuts", "_shots_before_names"): P.pop(k, None)
        json.dump(P, open(os.path.join(proj, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        run, best = 0.0, 0.0                                 # longest plain A-roll stretch (output seconds)
        for s in shots:
            dur = sum(max(0, min(s["t1"], y) - max(s["t0"], x)) for x, y in keep)
            run = run + dur if s["kind"] == "aroll" else 0.0
            best = max(best, run)
        print(os.path.basename(proj), f"{sum(y - x for x, y in keep):.1f}s", len(caps), "phrases", len(shots), "shots",
              len(S.get("scenes", [])), "scenes", len(credits), "collages", f"longest A-roll run {best:.1f}s")


def cmd_motifs(args):
    sys.path.insert(0, ILL)
    import library
    print(" ".join(sorted(library.MOTIFS)))


if __name__ == "__main__":
    {"draft": cmd_draft, "build": cmd_build, "motifs": cmd_motifs}[sys.argv[1]](sys.argv[2:])
