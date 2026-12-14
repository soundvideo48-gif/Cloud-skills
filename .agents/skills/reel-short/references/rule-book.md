# Rule Book — Editorial Kinetic Reel Style

This is the complete rule set for editing in the style of the 11 reference reels. It is built on your three design breakdowns (**Hook Text Design**, **Body Text**, **B-roll + Text**) and on frame-by-frame measurements of the references (see `Style Analysis.md` and `Video Breakdowns\`).

**MUST** = never break. **SHOULD** = default, break only for a reason. Sizes are for 1080×1920 at 30 fps.

---

## 0. The five laws

1. **Two voices.** Every line of text is either *connective* (small, light, white or grey) or *payload* (huge, secondary display font, accent colour). Nothing in between.
2. **Word lock.** Text appears on the spoken word, 2 frames before its onset, builds phrase by phrase, and clears when the next phrase starts.
3. **Illustrate the noun.** Every 2–4 s the picture changes to show what is being said: a number, list, named thing or metaphor.
4. **One accent.** One hue per video: a glowing pastel on video, a saturated sibling on paper. Everything else is white, black and grey.
5. **Snap in, hold still.** Entrances finish within 6 frames with an expo-out curve. Landed text never wobbles; only backgrounds drift.

---

## 1. Hook text design (from your breakdown)

- **MUST** find the hook where the clip begins: the strongest claim or question in the first sentence. If it is buried later, move that line to the front.
- **MUST** split the hook into important and not-so-important words.
- **MUST** set the important words in the **secondary font** (the special style: serif italic, wide heavy grotesk, Didone or condensed caps), **bold, in the accent colour**, with a soft glow.
- **MUST** place that special-font word at **lower-third centre**: centred horizontally, block centre at 58–66 % of the frame height.
- **MUST** **darken or blur the background** behind the hook. Use the standard bottom gradient plus a frame darken of 15–30 % and/or a background blur of 4–8 px for the hook's duration. The first 6–10 frames are a full-frame defocus-in (blur ≈20 px → 0).
- **MUST** show the **name tag with title** during the hook:
  - Position: lower-left.
  - Entrance: the box slides in from the left in 4 frames (expo-out) with blur, and the text follows 4–6 frames later, word by word.
  - Duration: it stays until the first cut (≈2–3 s).
- **SHOULD** change the picture by 2.5–3.0 s (first design scene, card or B-roll).
- **SHOULD** use a photo-card montage (cards swapping every 7 frames, with echo duplicates) when the hook names people, results or examples.

## 2. Body text (from your breakdown)

- **MUST** find the most important phrase in every caption phrase: one word or a tight two-word compound.
- **MUST** set that phrase **bigger than normal text** (2–4× the connective size) in the **thick secondary font**.
- **MUST** fit the rest of the sentence around it in reading order:
  - Words before it sit on the line above.
  - Words after it sit on the line below.
  - When the words before are short, they can tuck into the gaps on the left or right (interlock).
- **MUST** keep the **TEXT** above the **BLUR**: the bottom black gradient behind A-roll captions (starts at ≈60 % of height, 0 → 80 % black at the bottom).
- **SHOULD** keep a caption to 2–7 words (podcast chunk mode: 1–3 words).
- **MUST NOT** put two emphasis words of the same size on separate lines in one phrase. If two words matter, make the second one smaller or put it in a box.

## 3. B-roll + text (from your breakdown)

- **MUST** keep the caption going over B-roll. The voice continues and the text keeps building in the same lower-centre position.
- **MUST** grade B-roll so the text wins. Choose one of:
  - darkened bottom;
  - desaturated / black and white;
  - film grain or halftone;
  - a framed card on paper.
- **SHOULD** frame B-roll creatively instead of always full frame: porthole circle, rounded card with long shadow, 3D tilted card, polaroid, letterbox band, retro OS window, phone or laptop screen.
- **SHOULD** use special text devices on B-roll:
  - braces "{interest media}";
  - quotes;
  - a photo-filled bar behind a word;
  - a script word ("Entity");
  - a big word plus body copy (editorial poster).
- **SHOULD** change B-roll on each word for emotional lists (one word per 0.35–0.7 s shot), joined by fast slides in alternating directions or zooms.

---

## 4. Format and safe zones

| Item | Rule |
|---|---|
| Canvas | 1080×1920, 30 fps, H.264, AAC 48 kHz |
| Caption block centre | y = 58–65 % of height (≈1110–1250 px) |
| Caption width | at most 86 % of width (≈930 px); side margins ≥ 75 px |
| Faces | never cover the eyes or mouth; text over the chest |
| Name tag | x = 4.5 % (≈50 px), y = 72 % of height (≈1380 px) |
| Bottom gradient | from y = 60 % to 100 %, alpha 0 → 0.80, smoothstep |
| Platform UI | keep important text out of the bottom 8 % and the right 12 % on the last 300 px (Reels/TikTok buttons) |
| Top header (optional) | 3.5 % margins, micro caps 26–30 px |

## 5. Typography

### 5.1 Roles and sizes

| Role | Font look | Size | Weight / tracking | Colour on video | Colour on paper |
|---|---|---|---|---|---|
| Connective | clean sans | 46–58 px | regular or light, 0 tracking | white 95 % | near-black #1A1A1A or grey #6B6B6B |
| Tiny caps lead-in | sans caps | 30–38 px | medium, +300…+600 tracking | white | grey |
| Emphasis | secondary display font | 110–180 px | bold / display | accent pastel + glow | accent saturated |
| Hero word (1 per scene max) | secondary or huge light sans | up to 230 px, ≤ 86 % width | — | accent or white | ink |
| Big white | primary sans bold | 80–110 px | semibold/bold | white | ink |
| Box / pill word | sans semibold or caps | 50–70 px | — | white on accent box / accent on cream pill | same |
| Name | sans medium | 40–46 px | — | dark grey on frosted white, or white on frosted dark | — |
| Title | sans regular | 24–30 px | — | 80 % opacity | — |
| Body copy (posters) | sans | 26–32 px, line height 1.3 | regular + bold keywords | — | ink |
| Micro labels | mono or tiny caps | 20–26 px | +200 tracking | — | grey |

### 5.2 Font pairs (one pair per video)

| Preset | Secondary (payload) | Primary (connective) |
|---|---|---|
| Editorial Serif | condensed serif italic (Instrument Serif Italic / Editorial New Italic) | Inter / Poppins Regular |
| Wide Grotesk | wide heavy grotesk (Clash Display / Syne ExtraBold / Montserrat Black) | Poppins Light / Inter Light |
| Didone | Playfair Display Bold (+ Italic) / Bodoni | Poppins / Montserrat |
| Poster Caps | Bebas Neue / Anton | Inter / Poppins |
| Neo-Grotesk Caps | Inter / Helvetica Now caps (medium) | same, light |
| Huge Light | Poppins/Inter Light at hero size | same, regular |

- **MUST** use one display face per video.
- **SHOULD** use lowercase for emphasis words and caps only for tiny lead-ins or poster words.
- **SHOULD** turn punctuation into a device: an accent full stop, an accent "?", quote marks around the word, braces, or three accent dots after the final word.

## 6. Colour

- **MUST** pick one accent and use it in two strengths:
  - pastel + glow for text over video;
  - saturated for boxes, pills, charts and paper scenes.
- **MUST** keep connective text white on video and ink/grey on paper.
- **MUST** add glow to accent words on video: same hue, 25–40 % opacity, blur ≈ 12–24 px.
- **SHOULD** keep design scenes to 3 colours (background, ink, accent) plus photos.
- **SHOULD** grade B-roll toward neutral, desaturated or black and white, so the accent is the only saturated thing.

Palette presets (from the references):

| Preset | Video accent | Paper accent | Paper / bg | Ink | Extra |
|---|---|---|---|---|---|
| lavender-serif (v05) | #C9C3F5 | #5B4FD6 | #F3F0EA | #1C1C22 | navy #24304A |
| lilac-grotesk (v06) | #C8A6F7 | #7A3CF0 | #F4F3F6 | #17151C | lilac #D9C2F7 |
| lime-editorial (v11) | #DDF77E | #8DB52A | #F2F1EC | #111111 | — |
| golden-wide (v10) | #F6D23A → #FFF2A8 | #E0A800 | #F2F0EB | #2B2B2B | orange #E9572B |
| coral-pill (v07) | #F2B6A6 / cream pill #F6E9DC | #E5533A | #F7F3EF | #1E1E1E | blush #F6D5CB |
| pink-label (v08) | #FFFFFF on navy | #E8407F | #EDEDED | #223241 | cream #F3EEE6 |
| espresso-didone (v09) | #F3E6D6 | #4B2420 | #EFE5D8 | #2A1714 | wine #9C3B4A, gold #C8A15A |
| mint-mono (v01) | #BFE8C4 | #3E9B5A | #EDEDED | #111111 | B&W B-roll |
| amber-night (v02/v03) | #F5D9A0 | #F5A524 | #0B0B0C | #FFFFFF | lavender #B9C3FF |

## 7. Caption logic (script to screen)

1. **Phrase-ify.** Split the transcript into phrases at punctuation, at breaths (gaps > 0.3 s), or after 6 words / 2.6 s.
2. **Pick the payload.** In each phrase choose the emphasis by these priorities:
   - numbers, money and percentages;
   - proper nouns and named things;
   - the noun, verb or adjective that carries the claim;
   - both sides of an "X, not Y" contrast (in separate phrases).
   Never a function word.
3. **Lay out.** Words before the payload go on the line(s) above (≤ 4 words per line), the payload on its own line, and the words after it on the line(s) below.
4. **Time.** Each word's in-point = spoken onset − 2 frames. The phrase out-point = the next phrase's first in-point (hard cut), or a 3-frame blur-out when a scene change follows.
5. **Hook hold.** On the first shot, nothing appears before the defocus-in completes (frame 8–10).
6. **No karaoke.** Never highlight the current word, scroll text, or carry words across phrases.
7. **Pre-show exception.** When the whole phrase *is* the keyword (a pill/label phrase like "THOUGHTS INTO REALITY"), show the whole pill on its first word.

## 8. Animation timing table

| Animation | Frames | Curve | Details |
|---|---|---|---|
| Connective word in | 3 | expo-out | opacity 0→1, blur 6→0 px, rise 10→0 px |
| Emphasis word in | 5 | expo-out | opacity 0→1, blur 18→0 px, scale 108→100 % |
| Serif-italic letter ghost-in | 6 (+1 per letter stagger, max 10) | ease-out | per-letter opacity, left to right |
| Tiny caps in | 3 | ease-out | opacity only |
| Phrase clear | 0 | — | hard cut on the next phrase |
| Phrase exit to a new scene | 3 | ease-in | blur 0→14 px, scale 100→95 %, opacity → 0 |
| Hook / shot defocus-in | 8 (6–10) | expo-out | full-frame blur 20→0 px |
| Name tag box | 4 | expo-out | slide from x = −width, blur 10→0 |
| Name tag text | +5 after box, 2 frames between words | fade | — |
| Name tag out | 4 | ease-in | fade, or hard out on the cut |
| Highlight box | 7 | expo-out | width 4 px → full, left to right; text masked by the box |
| Pill / chip / list item | 5 | out + 3 % overshoot | rise 40 px in a mask; icon pops 2–3 frames later |
| Typewriter | speech-locked | linear | letters spread across each word's duration; cursor "\|" stays; box grows with text |
| Counter | 18–36 | expo-out | ends exactly on the spoken number |
| Chart / line / ellipse draw | 24–45 | ease-in-out | — |
| Zoom-in transition (`zoom`) | 5 before + 6 after the change | expo-in, then expo-out | outgoing 100→145 % with zoom blur; incoming keeps zooming in 78→100 % (mirrored edges hidden by the blur) |
| Soft zoom (`zoom-soft`, jump cuts) | 3 before + 4 after | expo-in, then expo-out | outgoing 100→110 %, incoming 93→100 %, light zoom blur |
| Slide / push (`slide-left/right/up/down`) | 5 before + 6 after | expo-in-out | both shots travel together; motion blur along the travel |
| Shape morph (`morph`) | 6 before + 9 after | cubic in-out | accent shape grows from the centre and morphs circle → squircle → full frame; the next shot follows inside it; the outgoing shot eases 100→106 % behind |
| Accent: white flash / light leak / glitch | 1–8 | — | only layered on a zoom, slide or morph (`"zoom+flash"`), at most one every 6–8 s |
| Design camera | whole shot | linear | push 100→105 % or a 1–2° drift |
| Decor float | 60–90 | sine | ±10–20 px |

## 9. Pacing and structure

- **Shot length:** median 1.0–2.5 s; hook montage cards 7 frames; word montages 10–20 frames; design scenes 45–90 frames (cap 165).
- **Change the picture every 2–4 s.** Never run more than 4 s of untouched A-roll. Use alternatives:
  - a soft zoom-in to the other framing (100 % ↔ 112 %) or a different angle;
  - a design scene;
  - B-roll.
- **Tighten speech.** Remove dead air so gaps between words are ≤ 0.25 s. The target is 3.2–4.2 words/s.
- **Structure:**
  - Hook (0–3 s).
  - Turn (3–6 s, first card or design scene, entered with a morph).
  - Body (alternate A-roll ↔ illustrations).
  - Payoff (last 3–5 s on A-roll, final emphasis + accent punctuation; optional end wordmark).

## 10. Transitions

Every shot change is a **zoom-in, a slide or a shape morph**. **MUST NOT** hard-cut or dissolve between shots, including at A-roll jump cuts. (The only exception is the opening defocus-in on the first frame.)

| Use | Transition |
|---|---|
| A-roll jump cut → A-roll (default) | `zoom-soft`: a small zoom-in that hides the jump |
| A-roll → design scene | `morph`: an accent shape grows and morphs into the new scene |
| Design scene → A-roll, or scene → scene | `slide-left` / `slide-up` (push); alternate directions |
| Into B-roll, big reveal, new section | `zoom`: a hard zoom-in through the change |
| Between two B-rolls / list hits | `slide` in alternating directions, or `zoom` |
| Peak beat (at most one every 6–8 s) | an accent on top of one of the above: `zoom+flash`, `slide+glitch`, `morph+leak` |
| **Never** | hard cuts, cross-dissolves, fades through black or white, page curls, spins, star wipes |

Give the caption before a scene change `exit: "blur"` so the text clears as the picture starts to move.

## 11. Scene library (illustration recipes)

| Scene | Recipe | Use when the script says… |
|---|---|---|
| **Text card** | off-white paper, connective in ink, payload in a violet/accent highlight box that wipes on; exits by blur | a thesis line ("So the truth is…") |
| **Editorial poster** | paper + tiny tracked header caps + giant display word + 2–3 lines of body copy + micro labels + watermark | a definition or identity line ("You are now an Entity") |
| **Media card** | B-roll in a rounded card (radius 28 px) with a long 45° accent shadow or a 3D tilt, on paper; text above | an example or action |
| **Porthole / polaroid** | B-roll in a circle or polaroid frame, dark vignette | money, memories, "the secret" |
| **Letterbox band** | 16:9 or 2.35:1 strip on grey/black, text over or under | podcasts, cinema, "imagine…" |
| **UI window** | macOS / Win95 / XP / iOS card holding a photo, video or typing text | apps, software, social media, bios |
| **List build** | folders / pills / chips / icon row, one item per spoken item | any list of 2–5 items |
| **Counter** | huge number rolling to the spoken value | any number |
| **Chart** | pie/donut (percent), bars (growth), line (algorithm/trend) | statistics, growth, comparisons |
| **Cut-out stage** | B&W cut-out person on paper/sky with props or planets | lifestyle metaphors |
| **Word montage** | 3–6 B-roll shots, one word each in bold condensed caps | emotional or rapid lists |
| **Dossier / typewriter** | paper, mono typing with cursor, stamps, ID photos | stories, backgrounds, "here's who…" |
| **Split screen** | two rounded cards stacked (host top, guest bottom), 16 px gutters | interview back-and-forth |
| **Name title** | huge serif italic name behind or over the head + small role | introducing a guest |

## 12. Effects rules

- **MUST** put the bottom gradient on every A-roll shot.
- **SHOULD** add film grain (2–4 %) to paper and sky backgrounds.
- **SHOULD** use ghost type at most once or twice per video: a giant blurred serif copy of the sentence in the bottom gradient, 20–30 % opacity, drifting at about 60 px/s.
- **MUST** use hit accents (flash, light leak, RGB split / glitch) only layered on a zoom, slide or morph, on peak beats only: at most one every 6–8 s.
- **SHOULD** keep long shadows at 45° to the lower-right in the accent colour, fading out.
- **SHOULD** sign with a small watermark or "EDITED BY" micro caps on design scenes if the brand wants it.

## 13. Quality checklist (run before export)

- [ ] Hook: emphasis word at lower-third centre, background darkened/blurred, name tag visible, first visual change ≤ 3 s.
- [ ] Every phrase has exactly one payload (or a deliberate none), and it is never a function word.
- [ ] Text lands within 0–3 frames *before* each spoken word; nothing appears late.
- [ ] No caption covers the eyes or mouth, and none sits under the platform UI.
- [ ] One accent colour and one display face throughout.
- [ ] No plain A-roll stretch longer than 4 s; every list, number and named thing is illustrated.
- [ ] No hard cuts or dissolves: every shot change is a zoom, slide or morph; hit accents are rare and on beats.
- [ ] Dead air removed; speech 3.2–4.2 words/s.
- [ ] The ending lands on an emphasis word with accent punctuation or dots.
