# Presets: one look per reel

Each preset is one reference reel's look: accent colours, font pair, emphasis behaviour and name-tag style. Pick one per video and never mix two. The values live in `assets/presets.json`. Override single keys with `"style": {...}` in plan.json, for example a brand accent `"accent": "#9AD0FF", "accent2": "#1F6FD1"`.

| Preset | Reference | Payload font (role) | Accent on video / on paper | Character | Name tag |
|---|---|---|---|---|---|
| `lilac-grotesk` | v06 Grace Beverley | wide heavy grotesk (`wide_heavy`) | lilac #C8A6F7 / violet #7A3CF0 | clean, modern, violet highlight boxes, drifting lilac circles | frosted light |
| `lavender-serif` | v05 Vanessa Lau | condensed serif italic (`serif_italic`), letter fade-in | lavender #C9C3F5 / #5B4FD6 | soft, editorial, creator vlog | glass |
| `lime-editorial` | v11 Marina × Amjad | serif italic, lowercase, tiny caps lead-ins | lime #DDF77E / #7FA51F | magazine interview, huge serif name title | title |
| `golden-wide` | v10 Maria Wendt | wide heavy grotesk, gold gradient fill | gold #F6D23A→#FFF2A8 / #E0A800 | warm, bold, business | glass |
| `coral-pill` | v07 Sarah Perl | all caps; payload = cream pill with coral text + asterisk icon | cream #F6E9DC / coral #E5533A | podcast, editorial header | header |
| `pink-label` | v08 | label-maker strips: navy for connective, pink for payload | white on navy / pink #E8407F | punchy, social-media strategy | solid |
| `espresso-didone` | v09 Louise Taylor | Didone serif (`didone`) | cream #F3E6D6 / espresso #4B2420 | beauty, wellness, science; pair with a `titlecard` header | light |
| `mint-mono` | v01 Shelby Sapp | huge light sans, lowercase | mint #BFE8C4 / #3E9B5A | money, business; B&W B-roll; tiny caps lead-ins | solid |
| `amber-night` | v02 / v03 | condensed poster caps with strong glow | cream-amber #F5D9A0 / #F5A524 | dark, cinematic, warm | glass |

## Font roles and what resolves on this PC

The renderer takes the first font in each role's list that it finds:

1. the skill's `fonts/` folder;
2. the user's font folder;
3. the Windows font folder.

| Role | Best (free, Google Fonts / Fontshare) | Fallback already installed here |
|---|---|---|
| `serif_italic` | Instrument Serif Italic, PP Editorial New Italic | Georgia Pro Condensed Italic, Bodoni MT Condensed Italic |
| `didone` | Playfair Display Bold, Gloock | Bodoni MT Bold |
| `wide_heavy` | Clash Display Semibold, Syne ExtraBold, Unbounded Bold | Montserrat ExtraBold |
| `condensed_caps` | Bebas Neue, Anton | Bebas Neue, Anton (installed) |
| `cond_bold` | Roboto Condensed Bold | Roboto Bold Condensed, Arial Nova Cond Bold |
| `light` / `regular` / `medium` / `bold` | Inter | Poppins (installed), Segoe UI |
| `mono` | JetBrains Mono, Space Mono | Consolas |
| `script` | Great Vibes | Great Vibes (installed) |

**Installed upgrade (in `fonts/`):** Instrument Serif Italic (`serif_italic`), Playfair Display Bold and Bold Italic (`didone`, `didone_italic`), Syne ExtraBold (`wide_heavy`), Inter Light/Regular/Medium/SemiBold/Black (`light` to `black`) and JetBrains Mono (`mono`). Bebas Neue/Anton, Roboto Bold Condensed and Great Vibes still come from the installed fonts. `fonts/README.md` lists the optional extras (Clash Display, PP Editorial New). Ask the user before downloading any more fonts.
