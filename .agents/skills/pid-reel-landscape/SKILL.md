---
name: pid-reel-landscape
description: PID reel (Landscape). Turns a raw 16:9 talking-head sermon or speech clip (speaker on a dark background) into a cinematic documentary "storytelling" edit, then also renders it natively as a 1080×1920 vertical reel. Captions pop on exactly with each spoken word (forced alignment), with condensed captions, serif lines announced by glowing or orange boxes, orange payload boxes, giant words behind the speaker's head (matte), orange words on the shirt, negative strobes, exposure flash cuts, a 3×3 block wipe, light-leak burns, black-and-white archival B-roll held 4–5 s (full, framed, collage, torn orange paper), slow camera push-ins and pull-outs with pans, matched sound effects under the untouched voice, and a glitch end card "Hugo's Audio & Visuals Hub / Follow for More". Use this skill whenever the user says "PID reel", "PID reel landscape", "storytelling edit", "documentary edit", "like the PID video", or sends a landscape sermon or talking-head clip and wants it cut in this style, in 16:9 or 9:16. Not the vertical Glass & Glow illustration style (that is pid-style).
---

# PID reel (Landscape)

You edit one landscape talking-head clip into the documentary "storytelling" style, then render it twice:
- **16:9**, 1920×1080;
- **9:16**, 1080×1920, re-laid out natively rather than cropped.

The reference project is `C:\Users\Family Fellowship\Downloads\ECC\Reanimate - Storytelling Edit\` (PID.mp4 →
`PID_storytelling_edit_v3.mp4` and `PID_storytelling_edit_vertical.mp4`). `examples/pid/` holds its `beats.py`, `meta.json`
and B-roll queries. Read the example `beats.py` before you plan a new one: it is the style, written down.

`<skill>` is this folder. `<P>` is the project folder, `<video name>_pidreel\` next to the raw video by default.
The scripts need Python (numpy, PIL, cv2, soundfile, scipy, torch/torchaudio) and `ffmpeg` (system `ffmpeg`,
or the **reanimate** skill's `scripts/` folder: bun + Playwright + `ffmpeg-static`, called `FF` below).

## The style rules

1. **Word lock.** Every caption appears on the first frame of its spoken word. Timing comes from forced alignment,
   never from raw Whisper times, which run about 0.15 s early and up to 0.6 s early.
2. **Grammar per phrase:**
   - **`cond`:** condensed white words that build line by line and clear when the next phrase starts.
   - **`serif_line`:** small italic lines for connective sentences. Each word is announced by a 2-frame glowing white box,
     or an orange box (`boxes="orange"`) for contrast lists.
   - **`payload_box`:** one orange box payload for the key noun of a sentence.
3. **Around the head.** Big white `behind()` words sit behind the head on names and titles of God, and on images like
   "straight line". The **orange** emphasis words go on the **shirt** (`shirt()`), never over the face.
   Put a one-frame `negative()` strobe before each orange word.
4. **B-roll.** Use black-and-white archival stills, one per idea, each held **about 4–5 s**, with captions running on top.
   - Never cover a behind-word or shirt-word moment: those need the speaker on screen.
   - Modes:
     - `full`: dimmed 0.5–0.8 so the white captions read, with a push-in (pass `parallax=True` to float a separated foreground framed card in opposing parallax).
     - `framed`: a print on a blurred copy of itself (with 3-plane parallax when `pan` is set).
     - `collage`: 3 prints slam in on the spoken items, separated on distinct Z-depth planes (`-0.55`, `+0.45`, `+1.55`).
     - `torn`: orange torn paper, for writing and story ideas, counter-drifting over the photo.
   - **Parallax & dolly:** pass alternating dolly-in / dolly-out `zoom` (e.g. `[1.04, 1.18]` / `[1.18, 1.04]`) and `pan=[dx, dy]` (e.g. `[84, -20]` / `[-84, 20]`) on every `photo()` call so B-roll never looks static.
   - Enter on the spoken word with a flash or a sound.
5. **Accents** happen about once every 6–8 s:
   - `burn()` (light leak) 3 frames before a new section;
   - `flashcut()` on an emotional word;
   - `blockwipe()` on a question that opens a new thought.
6. **Camera.** A slow push-in and pull-out every ~3.5 s with a small pan. `build.py` adds it automatically.
   It never crops the top, and it is off during photos and the end card.
7. **Sound.**
   - The speaker's audio stays untouched.
   - Sound effects come from `<skill>/sfx/clips/*_novoice.wav`, about 14 dB under the speech (tails 16 dB).
   - Only the effects bus is ever lowered to avoid clipping.
   - These clips were cut from a third-party reference edit, so they are fine for drafts. For anything the user publishes,
     suggest their own library: `E:\My Edits For Skills\Sound Effects`, when the drive is mounted.
8. **Ending.** The last caption fades with the footage, a fade to black, then a 3 s glitch end card. The text comes from
   `meta.json › endcard`, default "Hugo's Audio & Visuals Hub / Follow for More". Never use another brand.

## Workflow

Each **Stop** is real: end the turn and wait for the user.

### 1. Intake

- Ask for, or confirm, the raw video path.
- Probe it with `FF -i <video>`. Note fps (24 expected), the frame count and the resolution.
- Create `<P>` and extract the footage frames and the voice:
  ```
  FF -i <video> -q:v 3 <P>/plates/%04d.jpg
  FF -i <video> -vn -c:a pcm_s24le <P>/voice.wav
  ```
- Look at a few plates. Write `<P>/meta.json`:
  ```json
  {"frames": <count>, "head": [<head centre x>, <head top y>], "hide": [], "endcard": ["Hugo’s Audio & Visuals Hub", "Follow for More"]}
  ```
  Measure `head` in 1276×718 units (pixel × 1276 / width). PID was `[600, 83]`.
- The background must be dark for the mattes. If it isn't, say so and plan without `behind()` words.

### 2. Transcribe and align

```
python -I "<reel-short skill>/scripts/transcribe.py" <video> <P> --model large-v3-turbo
python -I <skill>/scripts/align_words.py <P>/transcript.json <P>/voice.wav
```

- `align_words.py` runs locally with a wav2vec2 model that is already cached. It keeps the Whisper version as
  `transcript_whisper.json`.
- Show the transcript with word indices. Fix spellings.
- List any unclear words. Those go in `meta.hide`, and you tell the user they are left off screen.

**Stop.**

### 3. Beat plan

Write `<P>/beats.py`: device calls per sentence, then the `photo(...)` B-roll calls.

- The devices are documented at the top of `scripts/build.py`.
- `f(i)` is word i's frame and `txt(i)` its text.
- Use `Y(landscape, portrait)` for any position that differs between the two layouts.

Show the user a table: time, sentence, device for each phrase, B-roll still, and the effect or sound.

**Stop** for approval.

### 4. B-roll

- List the searches, one key per photo idea, as `<P>/broll_queries.json` (see `examples/pid/broll_queries.json`).
- Tell the user how many searches it is and that it downloads up to 4 free-licence images each from Wikimedia Commons.
  **Wait for their OK.**
- Then run:
  ```
  python -I <skill>/scripts/pd_search.py <P>/broll <P>/broll_queries.json 4
  ```
- Make a contact sheet and pick by eye. Avoid images with modern logos, watermarks or misleading content.
- Copy the picks to `<P>/assets/broll/<key>_<n>.jpg`.
- Write `<P>/broll_credits.txt` from each folder's `credits.txt`. CC BY and CC BY-SA photos need a credit in the post.

### 5. Build, mattes, test frames

```
python -I <skill>/scripts/build.py <P>                # timeline.js + sfx_plan.json (16:9)
python -I <skill>/scripts/build.py <P> --portrait     # timeline_v.js + sfx_plan_v.json (9:16)
python -I <skill>/scripts/make_mattes.py <P> 18       # person mattes for the behind-the-head frames
python -I <skill>/scripts/audio.py <P>                # voice + sound effects -> audio_mix.wav
bash <skill>/scripts/render.sh <P> <n> <n> land 1     # one test frame; use vert for 9:16
```

- Render a test frame for each device type and each photo, in both layouts, and read them as a contact sheet.
- Check that every caption is readable over photos (raise `dim`).
- Check that behind-words show at least their top half above the head, and that nothing crops at the top.
- Check that orange words sit on the shirt.

### 6. Preview

- Run `bash <skill>/scripts/render.sh <P> 0 <END-1> land-preview 240`. It renders 640×360 in about 8 minutes.
- Encode it with `audio_mix.wav` and send it.

**Stop** for notes. Iterate by editing `beats.py`, rebuilding, and re-rendering only the affected range.

### 7. Final

- Render `land` and `vert` in the background. Each takes 25–40 minutes, so run one at a time or accept the slowdown.
- Encode each with:
  ```
  FF -framerate 24 -i <P>/render_<mode>/frames/%04d.png -i <P>/audio_mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart -shortest <out>.mp4
  ```
- Verify with ffprobe (size, 24 fps, duration = frames/24) and a contact sheet.
- Send both files. Report the B-roll credits, the hidden words and the sound-effects caveat.

## Files

- `engine/index.html`: the seekable canvas engine.
  - Layers: words, rect, invert, flashcut, burn, blockwipe, photo, paper, silhouette, fadeblack, endcard.
  - `TL.camera` holds the camera keys. `TL.size` and `TL.plate` handle the 9:16 layout.
  - URL params: `timeline`, `plates`, `mattes`, `assets`, `scale`, `from`, `to`.
- `scripts/build.py`: devices, ending and camera. Runs `<P>/beats.py` and writes the timelines and SFX plans for both layouts.
- `scripts/align_words.py`: CTC forced alignment of the transcript words.
- `scripts/make_mattes.py`: speaker mattes for the behind-the-head frames.
- `scripts/audio.py`: the sound-effects mix.
- `scripts/render.sh`: chunked headless capture.
- `scripts/pd_search.py`: free-licence B-roll search on Wikimedia Commons.
- `sfx/cues.json` + `sfx/clips/`: 22 cues, each with its onset and the visual event it was cut on.
- `fonts/`: Heathergreen (condensed), Instrument Serif Italic, Inter SemiBold (OFL).
- `examples/pid/`: the PID clip's `beats.py`, `meta.json` and `broll_queries.json`.
