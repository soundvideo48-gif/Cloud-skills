# plan.json — the edit plan the renderer reads

All times are **source seconds of the raw A-roll** (`spine.src`), the same timecode as `transcript.json`. The renderer maps them through `spine.keep`, so you can change the keeps without retiming anything else.

The exceptions are:

- shots with `"time": "output"`;
- `in` points of B-roll media (those are seconds inside that media file).

Relative paths resolve from the folder that holds plan.json.

```jsonc
{
  "version": 1,
  "preset": "lilac-grotesk",            // see presets.md
  "style": {"accent": "#C8A6F7"},       // optional: override any preset key (colours, sizes, fonts roles).
                                        // "text_shade": 0.55 adds a soft dark halo under captions on video:
                                        // use it when the speaker wears white or sits on a bright background
  "fonts": {"emph": "C:/fonts/ClashDisplay-Semibold.otf"},  // optional: role -> font file or role name
  "brand": "DOPEMOTIONZONE",            // watermark / "EDITED BY" text ("" = none)
  "output": {"w": 1080, "h": 1920, "fps": 30},

  "spine": {                             // the talking-head track; its audio is the reel's audio
    "src": "C:/raw/talk.mp4",
    "keep": [[0.00, 4.21], [4.80, 11.95]], // kept ranges IN PLAYBACK ORDER (reorder to move the hook to the front)
    "focus_x": 0.5, "focus_y": 0.5        // 9:16 crop centre for landscape/odd footage (0..1)
  },
  "media": {"city": "broll/city.mp4", "logo": "assets/logo.png"},   // ids for B-roll / images

  "hook":    {"t0": 0.0, "t1": 2.9, "darken": 0.22, "blur": 3},     // background treatment under the hook
  "nametag": {"name": "Grace Beverley", "title": "Entrepreneur", "t0": 0.1, "t1": 2.9,
              "style": "light"},        // light | glass | solid | title (huge serif name) | header (editorial header)
  "header":  null,                      // {"style":"titlecard","kicker":"Why Your Skin Ages","title":"Faster Than You Think?"}
                                        // or {"left":["SARAH PERL","FOUNDER · DOWNLOADSTELLA"],"right":["EDITED BY","DOPEMOTIONZONE"]}
  "gradient": {"start": 0.58, "strength": 0.82},   // bottom black gradient on A-roll/B-roll
  "ghost": [{"t0": 13.3, "t1": 17.1, "text": "the only way to scale", "opacity": 0.14, "speed": 70}],

  "shots": [ ... ],                     // see below; gaps are filled with plain A-roll
  "captions": [ ... ],                  // see below

  "music": {"src": "music/bed.mp3", "gain_db": -20, "in": 0},      // optional
  "sfx": [{"t": 2.9, "src": "sfx/zip.wav", "gain_db": -19.6}]      // optional, t = source time; written by scripts/sfx.py
                                        // (entries with "auto": true are transition sounds and are rebuilt on every run;
                                        //  entries with "lib": "<accent slug>" are accents and are kept)
}
```

## Shots

Every shot has `t0` and `t1` (source time), a `kind`, and `trans`, the transition into this shot. The style never hard-cuts or dissolves, so every shot after the first uses one of these motion transitions. The renderer composites the outgoing and incoming shots. Captions travel with their own shot: during a slide they ride along with it, and during a morph the next scene's caption is revealed inside the growing shape. A caption that spans the change, or any caption during a zoom, stays still:

- `zoom-soft` (the default when `trans` is missing): small zoom-in for A-roll jump cuts
- `zoom`: hard zoom-in through the change, with zoom blur (B-roll, big reveals, new sections)
- `slide-left`, `slide-right`, `slide-up`, `slide-down` (`slide` = `slide-left`): both shots push across together, with motion blur
- `morph`: an accent shape grows from the centre and morphs circle → squircle → full frame, and the next shot follows inside it (into designed scenes)

Accents can be added on top with `+`, at most one every 6–8 s:

- `flash` (white flash), `leak` (warm light leak), `glitch` (RGB split + block offsets), `whip` (horizontal blur), `punch` (incoming 112 % → 100 %), e.g. `"zoom+flash"`.

`defocus` (incoming blur → sharp) is only for the very first shot (the hook); the renderer adds it automatically. `cut` still works for compatibility, but this style never uses it.

When the raw video already has jump cuts baked in (a pre-cut short), put shot boundaries exactly on them so each one gets a transition.

| kind | fields |
|---|---|
| `aroll` | `zoom` (1.0 / 1.12, or `[from, to]` for a slow push), `focus_x`, `focus_y` (crop centre when zoomed, default 0.5 / 0.42), `gradient` (0–1 strength) |
| `broll` | `src` (media id or path), `in` (seconds into the file), `treat` (`none`, `bw`, `desat`, `dim`, `grain`, combined with `+`, e.g. `"bw+grain"`), `zoom` (default `[1.0, 1.06]` Ken Burns), `loop` |
| `design` | `bg`, `media`, `decor`, `labels`, `push`, `text_pos`, `text_scale`, `grain` (details below) |

Design-shot fields:

- `bg`: `paper`, `grey`, `black`, `blush`, `sky`, `blueprint`, `accent`, `"#RRGGBB"`, or `"image:<media id>"`.
- `media`: an object, or a list of them: `{src, in, style, box:[x,y,w,h], treat, delay, anim:"rise"|"none", tilt}`. Choose `style` from this table:

  | `style` | What it draws |
  |---|---|
  | `rounded` | rounded card + soft shadow |
  | `longshadow` | 45° extruded accent shadow |
  | `window` | macOS title bar with traffic lights |
  | `tilt` | 3D perspective card |
  | `polaroid` | white polaroid frame |
  | `porthole` | circle with a white ring |
  | `letterbox` | full-width band; `aspect` 2.35 by default |
  | `plain` | the media pasted as-is |

  `box` is given as fractions of the frame. Every style has a sensible default.
- `decor`: a list of `circles` (drifting extra-colour dots), `sparkles` (accent 4-point stars), `brackets` (viewfinder corners round the media) and `watermark` (brand micro caps).
- `labels`: static editorial micro-type `{text, x, y, align, size, font, color: ink|muted|accent|white|#hex, caps, tracking, in}`, where `in` = seconds after the shot starts.
- `push`: camera push across the shot (default 0.05 = 100 → 105 %).
- `text_pos`: caption block centre as a fraction of the height (default 0.22 with media, 0.46 without).
- `text_scale`: caption size multiplier on this scene (default 1.35).
- `grain`: true/false.

Text colours follow the scene automatically:

- **Video scheme** (A-roll, B-roll, and dark design backgrounds such as black, sky, blueprint or images): white connective text, emphasis in the glowing pastel accent.
- **Paper scheme**: ink connective text, emphasis in the saturated `accent2`.

## Captions

A caption is one phrase. Words build one by one, each 2 frames before its spoken start `t`. The whole caption clears when the next caption starts, or 1.2 s after its last word if there is a pause.

```jsonc
{"words": [
   {"w": "before", "t": 17.52, "e": 17.78},
   {"w": "they",   "t": 17.78, "e": 17.96},
   {"w": "make",   "t": 17.96, "e": 18.14, "br": true},       // br = start a new line here
   {"w": "a",      "t": 18.14, "e": 18.24},
   {"w": "decision","t": 18.24, "e": 18.60, "role": "emph"}
 ],
 "exit": "blur",        // optional: 3-frame blur-out (use before a scene change); default hard cut
 "style": "build",      // build (default) | chunk (all words at once, podcast style) | type (typewriter box)
 "pos": 0.62,           // optional block centre (fraction of height)
 "align": "center",     // center | left | right ; "x": 0.1 for left anchor
 "t1": 19.0             // optional explicit clear time (source)
}
```

Word fields:

- `role` (one of the following):

  | `role` | Rendered as |
  |---|---|
  | `small` (default) | connective voice |
  | `emph` | payload in the display font + accent + glow; gets its own line |
  | `caps` | tiny tracked caps lead-in |
  | `big` | large white/ink in the primary bold font |
  | `box` | white text on an accent box that wipes on; consecutive box words share one box that grows |
  | `pill` | cream pill + asterisk icon, rises in; consecutive pill words share one pill |
  | `label` | label-maker strip |

- `inline: true` keeps an emph/box/pill on the current line.
- `br: true` forces a line break before the word.
- `split: true` starts a new box instead of extending the previous one.
- `size`: a multiplier, e.g. 1.3.
- `count: true` (or a number of seconds) makes a numeric word roll up to its value, e.g. "$100,000", "80%".
- `dots: true` adds three accent dots after the word (use on the final word).

Preset modes change roles automatically:

- `emph_as: "pill"` (coral-pill) renders `emph` as pills.
- `text_mode: "labels"` (pink-label) renders `small` as navy label strips and `emph` as pink boxes.

## Common recipes

| Want | Plan |
|---|---|
| Move the best line to the front as the hook | reorder `spine.keep` so that range comes first; set `hook.t0/t1` to its source times |
| Remove a fluff sentence | delete its range from `spine.keep` (its captions disappear automatically) and delete its captions |
| Text card ("So the truth is…") | `design` shot, `bg: paper`, payload `role: box`, caption `exit: blur`, `trans: morph` |
| Back to the speaker after a scene | next `aroll` shot with `trans: slide-left` (or `slide-up`) |
| Big reveal | `trans: "zoom+flash"` on the revealing shot |
| Money / stat | `design` shot on paper or black, payload `count: true`, `size: 1.4` |
| List of 3 | three captions or words with `role: pill` (or `box`), each landing on its spoken item |
| B-roll with text | `broll` shot, `treat: "bw+grain"` or `"dim"`; captions continue automatically in the video scheme |
| Framed B-roll on paper | `design` shot with `media.style` = `longshadow`, `tilt`, `window`, `polaroid` or `porthole` |
| Cinematic band | `design` shot `bg: black` or `grey` + `media.style: letterbox` |
| Picture on a spoken name (Abraham, Jacob...) | `scripts/broll_names.py detect / fetch / apply`: `broll` shots starting 2 frames before the name, `trans: zoom` (or slides inside a list), marked `"auto_name"` |
| Emotional word montage | 3–6 consecutive `broll` shots of 0.4–0.7 s, each covering one word; that caption uses `role: big` or `emph` |
| Second camera feel | alternate `zoom` 1.0 / 1.12 on consecutive A-roll shots joined by `trans: zoom-soft` (the planner does this at every jump cut) |
