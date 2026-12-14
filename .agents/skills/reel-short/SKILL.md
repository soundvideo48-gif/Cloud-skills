---
name: reel-short
description: Edits raw talking-head footage into a vertical 9:16 Reel/Short/TikTok in the user's "editorial kinetic" style, learned from 11 reference reels (DOPEMOTIONZONE-style). It transcribes the raw video word by word, tightens dead air, and plans the hook with the user. It picks one payload word per phrase in a big secondary font, builds captions word by word on the spoken word, adds a name tag, and alternates A-roll with designed poster scenes and treated B-roll every 2–4 s. When the speaker names a person or place (Abraham, Jacob, Moses, Jerusalem), it cuts to a picture of them on that exact word, using public-domain paintings from Wikimedia/Openverse, Pexels/Pixabay stock or a generated title card. It shows a storyboard for approval, then renders the MP4 locally with Python + ffmpeg. Use this skill whenever the user sends raw video, a podcast clip, an interview or a talking-head recording and wants a reel, short, TikTok, short-form edit or captions in "my style" or "this style", or mentions the reel-short / reel style, hook text, body text, name tags, B-roll + text, or the reference videos, even if they don't say "skill".
---

# Reel Short

You are the editor and motion designer, and the user is the director. Together you turn raw footage into a reel in **one exact style**. The style is defined by `references/rule-book.md`, built from the user's 11 reference videos and their three design breakdowns (Hook Text Design, Body Text, B-roll + Text). Read the rule book before planning anything. Its five laws are the brief:

1. **Two voices.** Small light connective words, plus one huge payload word per phrase in the secondary font and accent colour.
2. **Word lock.** Text lands 2 frames before each spoken word, builds the phrase, and clears when the next phrase starts.
3. **Illustrate the noun.** The picture changes every 2–4 s to show what is being said.
4. **One accent.** A glowing pastel on video and a saturated sibling on paper; everything else is white, black and grey.
5. **Snap in, hold still.** Entrances take ≤ 6 frames with an expo-out curve; landed text never moves.

## Workflow

1. **Intake.** Raw video(s), speaker name + title, look/preset, B-roll.
2. **Transcribe.** Word-level transcript; confirm names and spellings. **Stop.**
3. **Hook + text plan.** Tightening, the hook, the payload word of every phrase, line breaks. **Stop.**
4. **Scene plan + storyboard.** Where A-roll, designed scenes and B-roll go, and the transitions, shown as a rendered storyboard sheet. **Stop.**
5. **Preview render** (half resolution). **Stop** for notes and iterate.
6. **Final render** at 1080×1920.

Each **Stop** is real: end the turn and wait. The user plans the edit *with* you. Never render the final before they approve the storyboard and the preview. Bundle all of a stage's questions into one message at the end of that stage.

Scripts live in this skill's `scripts/` folder. Run them with `python -I "<skill>/scripts/<name>.py" ...`. Each project gets its own folder: by default `<raw video folder>/<video name>_reel/`, holding `transcript.json`, `plan.json`, `plan.md`, `work/` (cache) and `renders/`.

## Stage 1: Intake

Ask for, or infer from the message:

- **Raw video path(s).** For several clips of one talk, ask the order. Landscape (16:9) footage is fine: it is cropped to 9:16 around `spine.focus_x`. Ask where the speaker sits if they are not centred.
- **Speaker name + title** for the name tag ("Grace Beverley · Entrepreneur").
- **Look.** Offer the presets in `references/presets.md` (9 looks, one per reference reel). Mention that a brand colour can override the accent.
- **B-roll / images** the user has, in a folder or as files, and any logos or screenshots of things that will be mentioned.
- **Name B-roll** is on by default: every Bible name the speaker says gets a cutaway on that word (Stage 4b). Don't ask about it; only mention it. Ask only if they want it off, want places too (Jerusalem, Egypt), or want the framed look instead of full frame.
- **Optional:** target length, must-emphasise words (product names, numbers), music bed, watermark/brand text ("EDITED BY …").
- **Sound effects** come from the user's folder `C:\Users\Family Fellowship\Downloads\My Edits For Skills\Sound Effects` by default (set in `assets/sfx_library.json`). Don't ask for them; only mention that you'll use them. Ask only whether they want none or a different folder.

## Stage 2: Transcribe

```
python -I scripts/transcribe.py "<raw.mp4>" "<project dir>" --model large-v3-turbo
```

- The script uses faster-whisper on the CPU, from the local model cache only. If it prints `MODEL_MISSING`, either pick another cached model (`small`, `base.en`) or **ask the user** before re-running with `--allow-download`, which downloads about 1–1.6 GB.
- For multiple clips, transcribe each one. Either concatenate the clips first with ffmpeg into one spine file (simplest) or work clip by clip.
- Show `transcript.md`. Point out low-confidence `(?)` words, names and brand terms, and fix spellings in `transcript.json`. Spellings show on screen, so they must be right.

**Stop.** Wait for corrections.

## Stage 3: Hook + text plan

1. Draft the plan:
   ```
   python -I scripts/plan.py "<project dir>" --video "<raw.mp4>" --preset <preset> --name "<Name>" --title "<Title>" [--brand X] [--keywords "a,b"]
   ```
   This writes `plan.json` (what renders) and `plan.md` (what you show). The draft:
   - tightens gaps > 0.3 s;
   - splits phrases;
   - picks one payload per phrase (numbers → names → content words);
   - lays the phrase out around the payload;
   - sets the hook to the first sentence;
   - splits the A-roll into shots at every jump cut and sentence, alternating 100 % / 112 % zoom, joined by `zoom-soft` transitions;
   - adds a couple of media-free design cards.

2. **Improve the draft yourself** before showing it. The planner is a heuristic and you are the editor. Read every phrase against the rule book §7 (caption logic):
   - **Hook (rule book §1).** Is the strongest line first? If it is buried, move its range to the front of `spine.keep` and set `hook.t0/t1`. Check the hook's payload word.
   - **Payloads.** Exactly one per phrase. It must carry the meaning, never a function word. Numbers and money always win (`count: true`). Proper nouns win. For an "X, not Y" contrast, give each side its own phrase. Change `role` in plan.json, and use `"inline": true` or `"br": true` for layout.
   - **Phrase splits.** 2–7 words each. A phrase must not end on "the / a / of / to". Split long phrases and merge orphans.
   - **Cuts.** Remove fluff, false starts and repeated takes from `spine.keep` (keep about 0.08 s before a word and 0.12 s after). The target is 3.2–4.2 words/s.
   - **Typos** and casing of on-screen words.

3. Show the user a compact table built from `plan.md`. Include:
   - the hook line, with the payload in **bold**, the name tag, and the hook time;
   - every phrase as `time | words before / **PAYLOAD** / words after`;
   - what was cut (the tightened length vs the raw length).

   Ask the user to confirm or change the hook, the payload words and the cuts.

**Stop.**

## Stage 4: Scene plan + storyboard

Plan the picture every 2–4 s using the scene library (rule book §11) and the recipes in `references/plan-format.md`. For each sentence, decide one of:

- **A-roll** (zoom alternation hides the jump cuts);
- **designed scene** with no media needed: text card with a highlight box, counter for numbers, poster with labels, cut-out-free cards;
- **B-roll** from the user's files: full frame with `treat` (bw, grain or dim), or framed on paper (longshadow, tilt, window, polaroid, porthole, letterbox);
- **word montage** for rapid emotional lists.

Rules of thumb:

- The first visual change comes by 2.5–3 s, usually a text card entered with a `morph`.
- Never leave more than 4 s of plain A-roll.
- Every number, list and named thing is illustrated (a number → `count`; a list → items landing on each spoken item).
- **Transitions: never a hard cut or a dissolve.** Every shot change is a zoom-in, a slide or a shape morph (rule book §10):
  - `zoom-soft` on A-roll jump cuts;
  - `morph` into designed scenes;
  - `slide-left` / `slide-up` back to the A-roll or between scenes (alternate directions);
  - `zoom` into B-roll and for big reveals.
- Accents (flash, leak, glitch) only on top of one of these (`"zoom+flash"`), at most once every 6–8 s.
- If the raw video already has jump cuts baked in (a pre-cut short), put shot boundaries exactly on them so each one gets a `zoom-soft`.
- Give the caption before a scene change `exit: "blur"`.
- End on the payoff line on A-roll, with `dots: true` on the final word.

Show the plan as a table:

| Time | Line | Scene | Media needed | Transition |
|---|---|---|---|---|

List exactly which B-roll file goes where. Where the user has no B-roll for a slot, propose a media-free design scene or keep the A-roll. Never invent footage.

Write the choices into plan.json (`media`, `shots`, caption tweaks), then run the name B-roll pass (4b) and the sound effects.

### Stage 4b: Name B-roll (names → picture on the word)

Whenever the speaker says a name (Abraham, Jacob, Moses, Isaac, David...), the picture cuts to that person **on the word**. The cutaway lands 2 frames before the name's spoken start, the same lead the captions use, so picture, caption and voice hit together. It holds about 1.5–2.4 s, then slides back to the speaker. A spoken list ("Abraham, Isaac and Jacob") becomes a fast montage, one picture per name, joined by alternating slides. Run it after the scene plan, because it splits whatever shot it lands on. Skip it for **PID Style** reels, which use illustrations only and never photos, unless the user asks for it.

```
python -I scripts/broll_names.py detect "<project dir>"                  # [--include places] [--names "Abraham,Jacob"]
python -I scripts/broll_names.py fetch  "<project dir>"                  # [--video] [--gen-cmd "..."] [--offline]
python -I scripts/broll_names.py apply  "<project dir>"                  # [--style framed --frame polaroid|porthole]
```

1. **detect** reads the word-level times in plan.json captions and matches them against the lexicon `assets/broll_names.json` (about 90 Bible people, plus 13 places with `--include places`). It writes `broll_names.json` and prints a table: output time, name and context.
   - It skips a name that appears in lower case.
   - It skips an ambiguous word (Job, Lot, Eli) at the start of a sentence.
   - It skips a name cut from the edit.
   - It skips a repeat of the same name within 8 s, unless that repeat is part of a spoken list.
   - Jesus and God are off unless `--include all`, because sermons say them constantly.
   - `--names "X,Y"` restricts the pass to those names and also accepts names that aren't in the lexicon.
   Check the table yourself, then set `"use": false` (with `"manual": true`) on any mention that isn't really the person, e.g. "Mark my words".
2. **fetch** downloads candidates into `<project>/broll/names/<name>/`. Before the first fetch of a project, tell the user how many names it will search and that it downloads up to 5 images per name from these sources, then wait for their OK.
   - **Wikimedia Commons** and **Openverse** need no key. They search the `art` words for classical paintings. Only public domain, CC0 and CC BY(-SA) results are kept, and the name must be in the title.
   - **Pexels** and **Pixabay** search the `stock` words for mood photos, or videos with `--video`. They run only if `PEXELS_API_KEY` / `PIXABAY_API_KEY` are set. The user creates free keys and sets them with `setx`. Never type a key yourself.
   - **Generated title card**: always made, in the reel's accent colour, with the name in the upper third and a tag line ("Father of many nations"). It is the fallback when nothing is found.
   - `--gen-cmd "<command>"` adds an AI-generated painting from any local generator. The command is called with `--prompt "..." --out file.png` and must write that file.
   It also writes `renders/broll_names_sheet.jpg`, a numbered contact sheet, and `broll_credits.txt` (author, licence and link for every download: put CC BY credits in the post caption).
3. Show the contact sheet to the user. To choose a picture, set `"pick": <number>` on a mention in `broll_names.json`. Otherwise repeated mentions cycle through the downloaded pictures. Edit `art` / `stock` on a name and run `fetch --refresh` if the results are off. Fix wrong pictures before applying: a misidentified person in a sermon is worse than none.
4. **apply** writes the cutaways into `plan.json`:
   - `full` (the default) is a full-frame `broll` treated `desat+grain` with a slow push, entered with a `zoom`.
   - `framed` puts the picture in a polaroid on black with the name and tag as labels.
   - It skips a cutaway in the last 1.5 s, so the reel ends on the speaker.
   - It's re-runnable: the shots from before the pass are saved in `_shots_before_names`. `clear` undoes the pass, and `--rebase` adopts hand-edited shots as the new base.
   - Use the payload word on the name itself, so the big caption and the picture land together.

Then re-run `sfx.py`, which puts a whoosh on each zoom-in and a zip on each slide. Name cutaways show in the storyboard like any other shot.

Add the sound effects:

```
python -I scripts/sfx.py "<project dir>" --list                                  # what the folder holds right now
python -I scripts/sfx.py "<project dir>" --accent "4.18=money" --accent "40.5=drop"  # source seconds = the spoken word
```

The script re-scans the SFX folder on every run, so sounds the user adds, renames or deletes are picked up. It does three things:

- It puts one transition sound on every motion transition, peaking on the change: `Zip` on slides and morphs, `Paper` on poster-to-poster slides, and `long Whoosh` on zoom-ins. Jump-cut `zoom-soft` transitions and the opening get none.
- It adds the accents you choose. Pick 5–8 per minute, on words the picture illustrates (money → `money`, a call → `message`, a counter → `digital`, submit → `click`, thrown away → `drop`); `--list` shows every accent and its use.
- It sets every gain from the speaker's measured level, so sounds peak 18 dB and average 14 dB under the voice. The user wants them clearly quieter than the speech.

Re-run it after any change to the shots; accents already in the plan are kept (`--reset` drops them). If `--list` shows new files under "NEW in folder", add them to `assets/sfx_library.json` with a role or an accent slug and a one-line use. Show the sounds as a small table beside the scene table.

Then render the storyboard:

```
python -I scripts/render.py "<project>/plan.json" --storyboard
```

This makes `renders/storyboard.jpg`: one frame per shot and per fully built caption, labelled with time and scene. Look at it yourself first. Check for:

- text clashing with faces;
- unreadable text;
- the wrong colour scheme;
- empty-looking scenes.

Fix what you find, then show the sheet to the user (send the image) with the scene table. Single frames are available via `--at 3.2,7.5` (output seconds).

**Stop** for approval or changes.

## Stage 5: Preview

```
python -I scripts/render.py "<project>/plan.json" --preview      # 540×960, a 40 s reel takes about 1 min
```

For fast iteration on one section, add `--range 12 20`. Send `renders/preview.mp4`. Ask about:

- timing of text versus speech;
- the payload choices;
- the scenes;
- the pacing.

Apply the notes to plan.json and re-render the affected range. **Stop** until the user approves.

## Stage 6: Final

```
python -I scripts/render.py "<project>/plan.json"                 # 1080×1920, H.264 CRF 17, AAC 192k -> renders/final.mp4
```

A full-resolution render runs at about 0.15× real time on this PC (a 45 s reel takes about 5 min), so run it in the background. Send the file. Report its length, its resolution, and anything that was approximated.

## What the renderer does (and doesn't)

It does:

- every caption role (small, emph, caps, big, box, pill, label), the typewriter and chunk styles, counters and end dots;
- the name tags (light, glass, solid, title, header) and the title-card header;
- the hook darken/blur, bottom gradient, ghost type and grain;
- A-roll zoom/push, B-roll treatments, and designed scenes (paper/grey/black/blush/sky/blueprint/accent/image backgrounds; rounded, long-shadow, window, tilt, polaroid, porthole and letterbox media; circles, sparkles, brackets and watermark decor; editorial labels);
- the shot transitions (`zoom`, `zoom-soft`, `slide-left/right/up/down`, `morph`), which composite both shots while captions travel with their own shot, plus accents layered on them (flash, leak, glitch, whip, punch) and the opening defocus-in;
- music and SFX mixing (sounds placed by `scripts/sfx.py`).

It does not:

- rotoscope (text behind the head);
- generate 3D props, cut-outs or charts;
- generate AI images by itself (`broll_names.py fetch --gen-cmd` can call a generator the user has);
- invent stock footage. Name B-roll downloads real open-licence pictures; anything else comes from the user.

When a slot calls for one of these, either:

- use the user's assets (a PNG cut-out works as `media` with `style: plain`);
- approximate with a design scene and say so;
- or note it as an After Effects finishing pass. The user owns After Effects 2024 and the `advanced-motion-graphics` skill for hero moments.

## Files

- `references/rule-book.md`: the complete style rules (read first).
- `references/plan-format.md`: the plan.json schema, every field, plus recipes.
- `references/presets.md`: the 9 looks, font roles, and recommended free fonts.
- `assets/presets.json`: preset values and font fallback lists (edit to add a brand preset).
- `assets/sfx_library.json`: the SFX folder path, which file plays on each transition, the accent sounds and what each is for, and how far under the voice they sit.
- `assets/broll_names.json`: the name lexicon for name B-roll. Each entry has a tag line, `art` (painting search), `stock` (photo search), aliases and an `ambiguous` flag. Add names here.
- `scripts/transcribe.py`, `scripts/plan.py`, `scripts/broll_names.py`, `scripts/sfx.py`, `scripts/render.py`.
- `fonts/`: the upgrade fonts (Instrument Serif, Playfair Display, Syne, Inter, JetBrains Mono; OFL licences in `fonts/licenses/`). Drop more here; ask before downloading any.
- The full study of the reference videos (per-video breakdowns, transcripts, contact sheets, timing strips, style analysis) is in `C:\Users\Family Fellowship\Downloads\My Edits For Skills\Breakdowns\`.
