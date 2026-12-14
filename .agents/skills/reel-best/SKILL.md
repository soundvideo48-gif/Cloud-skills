---
name: reel-best
description: Turns a raw talking-head sermon or speech clip (16:9 or 9:16) into a vertical 1080×1920 reel in the user's best-approved "reel-best" look, the one signed off on IGNITE Short 10 and then used for the other 14 IGNITE Shorts. It uses the golden-wide kinetic captions (one big gold payload word per phrase) with no name tag, no sound effects and the speaker's audio untouched. Every 3–8 s it cuts to a full-frame dusk-and-gold vector illustration of what is being said (storm, eye, open Bible, hourglass, furnace, crown…), never text on a plain background. Whenever a Bible person is named it shows ONE framed, clothed, public-domain painting on black with a script-font name and typewriter labels, never full frame and never nude figures. Use this skill whenever the user says "reel-best", "reel best", "best reel", "like Short 10", "same as the IGNITE Shorts", or asks to do more sermon Shorts/reels "the same way" / "in the same exact way", even if they don't say "skill". Built on the reel-short engine.
---

# reel-best

The look the user approved on 2026-12-11 (IGNITE 10 Dec, Short 10, then Shorts 1–15). Same engine as
**reel-short** (sibling `../reel-short/scripts`: transcribe.py, plan.py, render.py); this skill adds the
settings, an illustration library, a painting fetcher and a driver that turns a small per-reel `spec.json` into
`plan.json`.

## The rules (all from the user's own corrections)
- **1080×1920, 30 fps**, preset `golden-wide`, **no name tag, no SFX, no music**, audio untouched.
- Captions: driver's clean-up (one payload per phrase, 2–7 words, no phrase ending on "the/of/to"), sitting low
  (pos .76 over A-roll, stronger gradient + text_shade) so they never sit on the speaker's white shirt / mic.
- **No text on a plain background** ("use illustrations apart from the b-rolls"). Every design shot is a full-frame
  illustration from `scripts/illustrations/library.py` with the caption at the top (text_pos .2).
- **Name B-roll = ONE picture** ("use one picture in a b-roll"): a framed print (`style: photo`, box
  [.08,.15,.84,.47], 16 px border, ±2° tilt) on black + grain, script name at top-left, mono lines top and
  bottom; some B&W (`bw+grain`), some `desat+grain`, some `grain`. **Never full frame.**
- **No nudity** ("I dont want naked pictures"). Look at every candidate at a readable size before using it:
  reject bare chests, nude figures, cherubs, statues in the background. Adam & Eve and crucifixion paintings are
  almost always out — use an illustration (`eden_tree`, `cross_hill`) instead.
- Picture changes every ~3–8 s; keep any plain A-roll run ≲ 8 s (the build prints the longest run). First
  visual change by ~2.5–3 s. End on the speaker (A-roll) with the end dots.
- Transitions: `morph` into illustrations, `zoom` into collages, `slide-left`/`slide-up` back to A-roll,
  `zoom-soft` on the clip's own jump cuts (the yellow square at a morph's start is the morph shape — expected).
- Fix mis-heard words on screen with `fix` (Nigerian-English accents: "lead to" → "little", "mercy middle" →
  "messy middle"); cut a garbled line rather than guess. Drop profanity from captions only.

## Workflow
Default: draft → spec → storyboard check (you) → show the user the storyboard → final. If the user says
"go straight to final" / "I approve all ahead", skip the stops but still check every storyboard yourself.

1. **Draft** (transcribes if needed; one or many videos):
   `python -I scripts/reel_best.py draft "<video.mp4>" [...]` → `<video>_reel/draft.md` (phrases with source
   times and **payload**), `plan_draft.json`, a skeleton `spec.json`.
2. **Read draft.md** and write `<proj>/spec.json` (format: `references/spec.md`):
   - scenes: one illustration per idea, start/end on phrase starts (they snap within 0.5 s);
     `python -I scripts/reel_best.py motifs` lists the 51 motifs. Reuse is fine across reels.
   - collages: every Bible **person** named (Peter, Paul, Job, Joseph…) gets one painting on the name word,
     ~1.7–1.9 s. Jesus/God: illustrations instead.
   - fix / emph / cut as needed.
3. **Pictures** for collages: search Wikimedia (no key needed):
   `python -I scripts/pd_search.py "<pictures dir>" queries.json 6` with `{"key": ["Rembrandt Apostle Paul", ...]}`.
   It keeps only public domain / CC0 / CC BY(-SA), ≥700 px, writes `credits.txt`, backs off on HTTP 429
   (Wikimedia rate-limits hard — expect minutes). Make a contact sheet, **vet for nudity**, pick one per name.
   Keep downloads in their own folder (untrusted data). Gemini/AI generation: only if a GEMINI_API_KEY is set
   (it wasn't as of 2026-12-11); never type a key yourself.
4. **Build**: `python -I scripts/reel_best.py build "<proj>"` → plan.json, illustrations copied in (rendered on
   demand to `cache/png` with headless Edge via `scripts/illustrations/render_png.sh`; needs Git Bash), paintings
   copied to `broll/pd`, `broll_credits.txt`.
5. **Storyboard**: `python -I ../reel-short/scripts/render.py "<proj>/plan.json" --storyboard`
   → `renders/storyboard.jpg`. Look at it (shrink to 40 % to save tokens): captions readable, nothing on the
   face, collages framed, no long plain A-roll runs. Fix spec → build again.
6. **Final**: same command without `--storyboard` → `renders/final.mp4` (~0.15× real time; run in the
   background; several reels can render in parallel chains). Verify with ffprobe: 1080×1920, audio stream,
   duration = sum of `spine.keep`; grab a frame strip (`fps=1/7,scale=135:240,tile=10x1`) and look.
7. Report: per reel length + which paintings were used; credit any CC BY / CC BY-SA picture in the post caption.

## Files
- `scripts/reel_best.py` — draft / build / motifs.
- `scripts/illustrations/library.py` (+ `base10.py` helpers and the Short 10 Egypt scenes) — 51 SVG motifs.
  Add a motif = add an `m_<name>()` function returning `S(body)`; keep art below y≈680 (captions live above).
- `scripts/illustrations/render_png.sh <cache dir> [names]` — SVG → 1080×1920 PNG with Edge, 6 at a time.
  Launch Edge from bash like this; launching it from Python `Popen` never wrote the PNG.
- `scripts/pd_search.py` — Wikimedia Commons painting search + download + credits.
- `references/spec.md` — spec.json format and a full example.
- Engine requirement: reel-short's `render.py` must have the `photo` media style (added 2026-12-11).
- Worked examples: `C:\Users\Family Fellowship\Downloads\ECC\IGNITE 10 Dec Shorts 16x9\_scripts\s10style\*.json`.
