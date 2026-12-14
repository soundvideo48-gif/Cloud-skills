#!/usr/bin/env python3
"""Draft an edit plan (plan.json + plan.md) from a word-level transcript.

usage: python plan.py PROJECT_DIR --video RAW.mp4 [--preset lilac-grotesk] [--name "Grace Beverley"] [--title "Entrepreneur"]
                      [--brand DOPEMOTIONZONE] [--keywords "word,word"] [--max-gap 0.3] [--no-tighten] [--no-cards]

PROJECT_DIR must contain transcript.json (from transcribe.py). The draft follows the Rule Book:
  * tightens dead air (keeps = spoken ranges, gaps > max-gap removed)
  * splits speech into phrases and picks ONE payload word per phrase (numbers > names > content words)
  * lays each phrase out around its payload (words before above, payload alone, words after below)
  * hook = first sentence (darken + blur + name tag), defocus-in on the first frame
  * A-roll cut into shots at every jump cut / sentence, alternating 100% / 112% zoom (two-camera feel),
    joined by zoom-soft transitions (never a hard cut or a dissolve)
  * design cards enter with a shape morph (first) or a zoom-in, and the A-roll returns with a slide
  * a few media-free design cards (thesis line, numbers as counters) so the draft is never plain A-roll
  * a list of illustration slots (where B-roll or a designed scene should go) in plan.md for the user
It is a starting point: Claude and the user refine it before rendering.
"""
import os, sys, json, re, argparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STOP = set("""a an the and or but so of to in on at for with by from as is are was were be been being am i you he she it we they
me him her us them my your his its our their this that these those there here what which who whom whose when where why how
do does did have has had just really very actually like um uh okay ok yeah yes if then than because about into out up down
over can could would should will shall may might must gonna wanna gotta kind sort get got going go goes it's i'm you're
that's don't can't won't isn't aren't wasn't i've i'll you've we're they're there's what's let's also too even still
some any all each every one more most much many lot lots thing things something anything everything know mean think say
said says right well now then them though through while not no before after until during without within around again
ever always already only being basically literally maybe probably which along across toward towards against among upon
beyond onto""".split())
LIGHT = set("""make makes made making take takes took give gives gave put puts want wants need needs see sees saw look looks
feel feels felt use uses come comes came getting doing does means meant tell told try tried start started keep keeps
sit stand happen happens work works way time times""".split())
NUM = re.compile(r"[\d$%£€]")
LIST_CUE = re.compile(r",")


def norm(w):
    return re.sub(r"[^\w$%'\-]", "", w.lower())


def score(word, i, phrase, keywords, sent_start):
    raw = norm(word["w"])
    if not raw:
        return 0
    if raw in keywords:
        return 50
    if NUM.search(word["w"]):
        return 20
    if raw in STOP:
        return 0
    if raw in LIGHT:
        return 1.0  # light verbs / filler nouns only win when nothing better exists (threshold is 1.6)
    s = 1.0 + min(len(raw), 13) * 0.13
    if word["w"][:1].isupper() and not sent_start:
        s += 1.4  # proper noun / named thing
    if raw.endswith(("tion", "sion", "ism", "ness", "ment", "ity", "ship")):
        s += 0.5
    if raw.endswith("ly"):
        s -= 0.6
    if raw.endswith(("ing",)) and len(raw) < 7:
        s -= 0.3
    if i == len(phrase) - 1:
        s += 0.35  # payload usually lands at the end of a clause
    return s


def phrases_of(words, max_words=6, max_dur=2.6, gap_break=0.3):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["s"] - w["e"]) if nxt else 9
        end_punct = re.search(r"[.?!]$", w["w"])
        soft_punct = re.search(r"[,;:]$", w["w"]) and len(cur) >= 2
        forced = len(cur) >= max_words or (w["e"] - cur[0]["s"]) > max_dur
        if end_punct or soft_punct or gap > gap_break or forced:
            carry = []
            if forced and not (end_punct or soft_punct or gap > gap_break):
                # never end a phrase on a function word: carry it into the next phrase
                while len(cur) > 2 and norm(cur[-1]["w"]) in STOP and len(carry) < 2:
                    carry.insert(0, cur.pop())
            out.append(cur)
            cur = carry
    if cur:
        out.append(cur)
    # merge a dangling single function word into the next phrase
    merged = []
    for p in out:
        if merged and len(merged[-1]) == 1 and norm(merged[-1][0]["w"]) in STOP and not re.search(r"[.?!]$", merged[-1][0]["w"]):
            merged[-1] = merged[-1] + p
        else:
            merged.append(p)
    return merged


def sentence_ends(words):
    return {i for i, w in enumerate(words) if re.search(r"[.?!]$", w["w"])}


def tighten(words, dur, max_gap, pad_in=0.08, pad_out=0.12):
    keeps = []
    s = max(0.0, words[0]["s"] - pad_in)
    for i, w in enumerate(words[:-1]):
        nxt = words[i + 1]
        if nxt["s"] - w["e"] > max_gap:
            keeps.append([round(s, 3), round(min(w["e"] + pad_out, nxt["s"]), 3)])
            s = max(w["e"] + pad_out, nxt["s"] - pad_in)
    keeps.append([round(s, 3), round(min(dur, words[-1]["e"] + 0.35), 3)])
    return [k for k in keeps if k[1] - k[0] > 0.05]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--video", required=True)
    ap.add_argument("--preset", default="lilac-grotesk")
    ap.add_argument("--name", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--brand", default="")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--max-gap", type=float, default=0.3)
    ap.add_argument("--no-tighten", action="store_true")
    ap.add_argument("--no-cards", action="store_true")
    a = ap.parse_args()

    tr = json.load(open(os.path.join(a.project, "transcript.json"), encoding="utf-8"))
    words = [w for w in tr["words"] if w["w"].strip()]
    if not words:
        raise SystemExit("transcript has no words")
    dur = float(tr.get("duration") or words[-1]["e"] + 0.5)
    keywords = {norm(k) for k in a.keywords.split(",") if k.strip()}
    preset = a.preset
    presets = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "presets.json"), encoding="utf-8"))["presets"]
    if preset not in presets:
        raise SystemExit(f"unknown preset {preset}; options: {', '.join(presets)}")
    leadin_caps = presets[preset].get("leadin") == "caps"

    keeps = [[0.0, round(dur, 3)]] if a.no_tighten else tighten(words, dur, a.max_gap)
    ends = sentence_ends(words)
    widx = {id(w): i for i, w in enumerate(words)}

    # ---------------- captions
    phrases = phrases_of(words)
    captions = []
    for pi, ph in enumerate(phrases):
        first_i = widx[id(ph[0])]
        sent_start = first_i == 0 or (first_i - 1) in ends
        scores = [score(w, i, ph, keywords, sent_start and i == 0) for i, w in enumerate(ph)]
        best = max(range(len(ph)), key=lambda i: (scores[i], i)) if ph else None
        emph = set()
        if best is not None and scores[best] >= 1.6:
            emph.add(best)
            # tight two-word compound ("high income", "very viral")
            for j in (best - 1, best + 1):
                if 0 <= j < len(ph) and len(ph) >= 4 and scores[j] >= 0.85 * scores[best] and scores[j] >= 2.2:
                    emph.add(j)
                    break
        cw = []
        n_before = min(emph) if emph else len(ph)
        for i, w in enumerate(ph):
            item = {"w": w["w"].rstrip(",;:.") or w["w"], "t": round(w["s"], 3), "e": round(w["e"], 3)}
            if i in emph:
                item["role"] = "emph"
                if NUM.search(w["w"]) and re.search(r"\d{2,}", w["w"]):
                    item["count"] = True
            elif leadin_caps and emph and i < n_before and n_before <= 3:
                item["role"] = "caps"
            cw.append(item)
        # line breaks: a run of more than 5 small words is split into two balanced lines
        runs, cur_run = [], []
        for i in range(len(ph)):
            if i in emph:
                if cur_run:
                    runs.append(cur_run)
                cur_run = []
            else:
                cur_run.append(i)
        if cur_run:
            runs.append(cur_run)
        for r in runs:
            if len(r) > 5:
                cw[r[(len(r) + 1) // 2]]["br"] = True
        captions.append({"words": cw})
    if captions:
        last = captions[-1]["words"][-1]
        last["w"] = last["w"].rstrip(".!?")
        last["dots"] = True

    # ---------------- hook
    first_end = next((i for i in sorted(ends) if words[i]["e"] - words[0]["s"] >= 1.2), min(len(words) - 1, 8))
    hook_t1 = min(words[first_end]["e"] + 0.1, words[0]["s"] + 3.4)
    hook_t1 = max(hook_t1, words[0]["s"] + 1.6)
    # snap the hook end to a word start so the first cut lands on a new phrase
    nxt_words = [w for w in words if w["s"] >= hook_t1 - 0.05]
    if nxt_words:
        hook_t1 = nxt_words[0]["s"] - 0.04
    hook = {"t0": keeps[0][0], "t1": round(hook_t1, 3), "darken": 0.22, "blur": 3}

    # ---------------- shots: A-roll split at jump cuts + sentence starts, alternating zoom
    cut_pts = {round(k[0], 3) for k in keeps[1:]}
    sent_starts = [words[i + 1]["s"] - 0.04 for i in sorted(ends) if i + 1 < len(words)]
    cut_pts |= {round(t, 3) for t in sent_starts}
    cut_pts.add(round(hook["t1"], 3))
    cut_pts = sorted(t for t in cut_pts if hook["t1"] - 0.01 <= t < keeps[-1][1] - 0.3)
    bounds = [keeps[0][0]] + cut_pts + [keeps[-1][1]]
    # also split long stretches (> 4 s) at phrase starts
    phrase_starts = [p[0]["s"] - 0.04 for p in phrases]
    final_b = [bounds[0]]
    for b in bounds[1:]:
        while b - final_b[-1] > 4.0:
            mids = [t for t in phrase_starts if final_b[-1] + 1.5 < t < b - 1.0]
            if not mids:
                break
            final_b.append(round(min(mids, key=lambda t: abs(t - (final_b[-1] + 2.8))), 3))
        if b - final_b[-1] > 0.6 or b == bounds[-1]:
            final_b.append(b)
    shots, z = [], 1.0
    for i in range(len(final_b) - 1):
        t0, t1 = final_b[i], final_b[i + 1]
        if t1 - t0 < 0.2:
            continue
        sh = {"t0": round(t0, 3), "t1": round(t1, 3), "kind": "aroll", "zoom": z,
              "trans": "defocus" if i == 0 else "zoom-soft"}
        shots.append(sh)
        z = 1.12 if z == 1.0 else 1.0

    # ---------------- media-free design cards
    slots = []
    if not a.no_cards:
        last_card = -99
        for ci, cap in enumerate(captions):
            ws = cap["words"]
            t0, t1 = ws[0]["t"] - 0.1, ws[-1]["e"] + 0.05
            if t0 < hook["t1"] - 0.05 or t0 - last_card < 6.0 or t1 - t0 > 2.4:
                continue
            has_num = any(w.get("count") for w in ws)
            is_turn = ci > 0 and any(norm(w["w"]) in ("truth", "secret", "reason", "problem", "thing", "key", "point") for w in ws)
            if not (has_num or is_turn):
                continue
            card = {"t0": round(t0, 3), "t1": round(t1, 3), "kind": "design", "bg": "paper", "trans": "morph" if not slots else "zoom",
                    "decor": ["circles"] if preset in ("lilac-grotesk", "golden-wide") else [], "auto": "card"}
            if is_turn and not has_num:
                for w in ws:
                    if w.get("role") == "emph":
                        w["role"] = "box"
            cap["exit"] = "blur"
            slots.append(card)
            last_card = t0
        # insert cards into the shot list (split overlapping A-roll shots)
        for card in slots:
            new = []
            for sh in shots:
                if sh["t1"] <= card["t0"] or sh["t0"] >= card["t1"]:
                    new.append(sh)
                    continue
                if sh["t0"] < card["t0"]:
                    new.append(dict(sh, t1=card["t0"]))
                if sh["t1"] > card["t1"]:
                    after = dict(sh, t0=card["t1"], trans="slide-left")
                    new.append(after)
            new.append(card)
            shots = sorted([s for s in new if s["t1"] - s["t0"] > 0.15], key=lambda s: s["t0"])

    # ---------------- illustration slots for the user (one per sentence-ish, 2-4 s apart)
    sugg = []
    sents, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        if i in ends or i == len(words) - 1:
            sents.append(cur)
            cur = []
    for s in sents:
        t0, t1 = s[0]["s"], s[-1]["e"]
        if t0 < hook["t1"]:
            continue
        text = " ".join(w["w"] for w in s)
        cue = "number -> counter / chart" if any(NUM.search(w["w"]) for w in s) else \
              "list -> items build one by one" if text.count(",") >= 2 and len(s) / (text.count(",") + 1) <= 4 else \
              "named thing -> show it (B-roll / UI window / cut-out)" if any(w["w"][:1].isupper() for w in s[1:]) else \
              "metaphor/action -> B-roll or designed poster"
        sugg.append({"t0": round(t0, 2), "t1": round(t1, 2), "text": text, "idea": cue})

    plan = {
        "version": 1,
        "preset": preset,
        "brand": a.brand,
        "output": {"w": 1080, "h": 1920, "fps": 30},
        "spine": {"src": os.path.abspath(a.video), "keep": keeps, "focus_x": 0.5, "focus_y": 0.5},
        "media": {},
        "hook": hook,
        "nametag": {"name": a.name, "title": a.title, "t0": round(keeps[0][0] + 0.1, 3), "t1": hook["t1"]},
        "shots": shots,
        "captions": captions,
        "ghost": [],
        "header": None,
        "music": None,
        "sfx": [],
    }
    if not a.name:
        plan["nametag"] = None
    out_json = os.path.join(a.project, "plan.json")
    json.dump(plan, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------------- plan.md (human-readable, for approval)
    kept = sum(k[1] - k[0] for k in keeps)
    md = [f"# Edit plan draft — {os.path.basename(a.video)}", "",
          f"Preset **{preset}** · raw {dur:.1f} s → tightened {kept:.1f} s ({len(keeps)} kept ranges, gaps > {a.max_gap}s removed) · "
          f"{len(captions)} caption phrases · {len(shots)} shots", "",
          "## Hook", "",
          f"- {hook['t0']:.2f}–{hook['t1']:.2f} s: " + " ".join(
              (f"**{w['w']}**" if w.get("role") in ("emph", "box") else w["w"]) for c in captions for w in c["words"] if w["t"] < hook["t1"]),
          f"- Name tag: {a.name or '(none — add --name/--title)'}{' · ' + a.title if a.title else ''}", "",
          "## Captions (payload in bold, / = line break)", "",
          "| # | Time | Phrase |", "|---|---|---|"]
    for i, c in enumerate(captions):
        parts = []
        for w in c["words"]:
            tok = f"**{w['w']}**" if w.get("role") in ("emph", "box") else (w["w"].upper() if w.get("role") == "caps" else w["w"])
            if w.get("role") == "box":
                tok = f"[{tok}]"
            if w.get("br"):
                tok = "/ " + tok
            parts.append(tok)
        md.append(f"| {i + 1} | {c['words'][0]['t']:.2f} | {' '.join(parts)} |")
    md += ["", "## Shots", "", "| # | Source time | Kind | Notes |", "|---|---|---|---|"]
    for i, s in enumerate(shots):
        note = f"zoom {s.get('zoom', 1.0)}" if s["kind"] == "aroll" else f"{s.get('auto', '')} card on {s.get('bg')}"
        if s.get("trans"):
            note += f", {s['trans']} in"
        md.append(f"| {i + 1} | {s['t0']:.2f}–{s['t1']:.2f} | {s['kind']} | {note} |")
    md += ["", "## Illustration slots (decide together: B-roll file, designed scene, or keep A-roll)", "",
           "| Time | Line | Idea |", "|---|---|---|"]
    for s in sugg:
        md.append(f"| {s['t0']:.2f}–{s['t1']:.2f} | {s['text']} | {s['idea']} |")
    open(os.path.join(a.project, "plan.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"wrote {out_json} and plan.md: {len(captions)} captions, {len(shots)} shots, {len(slots)} auto cards, kept {kept:.1f}s of {dur:.1f}s")


if __name__ == "__main__":
    main()
