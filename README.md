# Antigravity Cloud Skills

This repository packages custom Antigravity skills under `.agents/skills/` so they are automatically discovered and loaded in **Antigravity Remote Cloud** workspaces.

## Included Skills

- **`reel-short`** (`.agents/skills/reel-short/`) — Editorial kinetic 9:16 Reel/Short/TikTok video editing engine.
- **`reel-best`** (`.agents/skills/reel-best/`) — Golden-wide dusk-and-gold sermon Shorts workflow built on `reel-short`.
- **`pid-reel-landscape`** (`.agents/skills/pid-reel-landscape/`) — Cinematic 16:9 documentary storytelling edit + native 9:16 vertical render.
- **`reanimate`** (`.agents/skills/reanimate/`) — Frame-by-frame animation cloning & headless capture engine (also used by `pid-reel-landscape` for rendering; run `bash .agents/skills/reanimate/scripts/setup.sh` once in a cloud sandbox to install `node_modules`).

## How to Use in Antigravity Remote Cloud

1. Push this repository to GitHub (private or public).
2. In **Antigravity Remote Cloud**, attach this GitHub repository to your cloud workspace.
3. Antigravity will automatically discover `.agents/skills/*/SKILL.md` and make all 3 skills available in your cloud sessions.
