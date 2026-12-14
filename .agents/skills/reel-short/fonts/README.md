The renderer checks this folder first, before the user's and the Windows font folders.

## Installed here (2026-11-29)

All are free under the SIL Open Font License; the license texts are in `licenses/`. They were downloaded from the official Google Fonts repository (github.com/google/fonts). The variable fonts were cut into static weights with fontTools, because the renderer (PIL) needs one file per weight.

| File | Role in assets/presets.json | Notes |
|---|---|---|
| InstrumentSerif-Italic.ttf | serif_italic | lavender-serif, lime-editorial payloads |
| InstrumentSerif-Regular.ttf | (spare) | not in any role list yet |
| PlayfairDisplay-Bold.ttf | didone | espresso-didone payloads, title cards, ghost type |
| PlayfairDisplay-BoldItalic.ttf | didone_italic | |
| Syne-ExtraBold.ttf | wide_heavy | lilac-grotesk, golden-wide payloads |
| Inter-Light / Regular / Medium / SemiBold / Black.ttf | light / regular / medium / bold / black | Inter Display optical size (opsz 32), tuned for large on-screen text |
| JetBrainsMono-Regular.ttf | mono | |

## Still using installed fallbacks

- condensed_caps: Bebas Neue and Anton.
- cond_bold: Roboto Bold Condensed.
- script: Great Vibes.

## Optional extras (not downloaded)

- **Clash Display Semibold** (Fontshare, free licence; download from fontshare.com). If present, it takes over `wide_heavy` from Syne. It is slightly narrower and closer to the v06/v10 references.
- **PP Editorial New Italic** (Pangram Pangram). Free for personal use only, so check the licence before client work.
- Gloock, Unbounded Bold, Space Mono, Roboto Condensed Bold (Google Fonts).

To add a font, drop the .ttf/.otf here under a file name that a role lists in `assets/presets.json`, or add its file name to that role's list.
