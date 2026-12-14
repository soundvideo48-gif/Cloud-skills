# spec.json (one per reel, in `<video>_reel/`)

All times are **source seconds** of the raw clip — read them from `draft.md` / `transcript.json`.

```json
{
 "hook_t1": 2.46,
 "cut":  [[16.1, 19.95]],
 "fix":  [[30.3, "Lead", "Little"], [30.5, "to", ""], [58.86, "Adibayo", "Adebayo"]],
 "emph": {"25.2": "scripture"},
 "scenes": [[2.72, 5.4, "door"], [15.18, 18.8, "open_bible"], [43.88, 47.9, "sunrise"]],
 "collages": [[9.9, "Corinthians", 2.0, "C:/path/_broll_pd/paul/paul_3.jpg", "Paul",
               "00 . 010. 1 COR 10:13 . CORINTH", "GOD IS FAITHFUL . 46.010.0013", "grain", 2],
              [37.26, "Elisha", 1.9, "pictures/elisha_1.jpg", "Elisha",
               "00 . 019. 1 KGS 19:19 . ABEL-MEHOLAH", "HE LEFT THE OXEN AND RAN . 11.019.0020", "desat+grain", -2, 0.45, 0.72]]
}
```

| key | meaning |
|---|---|
| `hook_t1` | end of the hook (darkened opening). Usually the end of the first phrase, before the first scene. |
| `cut` | extra source ranges to remove (fillers, garbled lines) on top of plan.py's gap tightening. |
| `fix` | `[t, old, new]` — change the on-screen word nearest t (match ignores punctuation/case). `new: ""` drops it (audio untouched). Applied after `emph`. |
| `emph` | `{"<phrase start t>": "word"}` — make that word the payload of the phrase starting nearest t. |
| `scenes` | `[t0, t1, motif]` — full-frame illustration from `library.py`. Edges snap to phrase starts (−0.067 s) within 0.5 s. Two scenes back to back slide-up into each other. |
| `collages` | `[t, word, dur, picture, Name, top line, bottom line, treat, rot, (focus_x, focus_y)]`. Starts 2 frames before the spoken `word` nearest t, lasts `dur` (1.7–2.0 s). `picture` absolute or relative to the project. `treat`: `bw+grain`, `desat+grain`, `grain`. A collage overrides an overlapping scene (the scene keeps any ≥1 s remainder). Focus moves the crop (landscape paintings with small figures). |

Label style: top `00 . <chapter>. <BOOK ch:v> . <PLACE>`, bottom `<SHORT KJV PHRASE> . <book#>.<ch>.<verse>` in caps.

Motifs (`reel_best.py motifs`): anchor ashes_flower book_quill bridge_fire butterfly calm_boat candle caravan
chains_broken clock coat crack_flower cross_hill crown diamond door double eagle eden_tree eye finish_flag furnace
grain heart hourglass house keys_bg ladder lantern lighthouse map maze mockers mountain open_bible prison puzzle
road_house rough_road runner_free runner_weight seed sinking smooth_road store storm_sea sunrise tangle target
tent_stars wall

Good pairings used so far: storm/trial → storm_sea, calm_boat; focus/look → eye, target; Scripture quoted →
open_bible; story/author/writing → book_quill; timing/waiting → clock, hourglass; way of escape → door, maze;
process/twists → rough_road, map, tangle; trials refine → furnace, diamond; growth → seed, butterfly;
God's faithfulness → anchor, lighthouse; ending well → finish_flag, sunrise, crown; restoration → double;
prison/past → prison, chains_broken; dream → tent_stars; plenty/famine → grain, store; weights → runner_weight,
runner_free; burn the bridge → bridge_fire; beauty from ashes → ashes_flower, crack_flower; mockers → mockers.
