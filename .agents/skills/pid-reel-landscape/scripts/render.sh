#!/usr/bin/env bash
# Render frames <first>..<last> of a PID reel project in chunks (virtual clock, one headless capture per chunk).
# Usage: bash render.sh <project> <first> <last> [mode=land|vert|land-preview|vert-preview] [chunk=120]
#   land  1920x1080 from timeline.js      vert  1080x1920 from timeline_v.js      *-preview: same at 1/3 size (fast)
# Reads <project>/plates/NNNN.jpg, mattes/NNNN.png, assets/; writes <project>/render_<mode>/frames/NNNN.png (NNNN = frame + 1).
# Needs the reanimate skill's scripts (bun + playwright).
set -e
P=$1; A=$2; B=$3; MODE=${4:-land}; C=${5:-120}; FPS=24
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
S=""
for cand in "$SKILL/../reanimate/scripts" "$HOME/.gemini/config/skills/reanimate/scripts" "$HOME/.claude/skills/reanimate/scripts"; do
  if [ -d "$cand" ]; then S="$cand"; break; fi
done
if [ -z "$S" ]; then
  echo "ERROR: reanimate/scripts not found next to this skill or under ~/.gemini/config/skills/reanimate/scripts" >&2
  exit 1
fi
case $MODE in
  land) TLF=timeline.js; SC=1.504702; VP=1920x1080;;  vert) TLF=timeline_v.js; SC=1.5045; VP=1080x1920;;
  land-preview) TLF=timeline.js; SC=0.501567; VP=640x360;;  vert-preview) TLF=timeline_v.js; SC=0.5015; VP=360x640;;
  *) echo "mode: land | vert | land-preview | vert-preview"; exit 1;;
esac
ROOT="$(cd "$P" && pwd)"; OUT="$ROOT/render_$MODE"; mkdir -p "$OUT/frames"
url() { python -I -c "import urllib.parse,sys;print('file:///'+urllib.parse.quote(sys.argv[1]))" "$(cygpath -m "$1" 2>/dev/null || echo "$1")"; }
URLP=$(url "$SKILL/engine/index.html"); UROOT=$(url "$ROOT")
for ((a=A; a<=B; a+=C)); do
  b=$((a+C-1)); [ $b -gt $B ] && b=$B
  FROM=$(python -I -c "print(round($a/$FPS,6))"); TO=$(python -I -c "print(round($b/$FPS,6))")
  DUR=$(python -I -c "print(int(round(($b-$a+1)/$FPS*1000)))")
  T="$OUT/chunk_$a"; python -I -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$T"
  ( cd "$S" && bun capture.ts --url "$URLP?timeline=$UROOT/$TLF&scale=$SC&from=$FROM&to=$TO&plates=$UROOT/plates&mattes=$UROOT/mattes" \
      --out "$T" --viewport $VP --trigger none --clock virtual --raf-hz 120 --fps $FPS --pre-roll 0 --wait-before 2500 --duration $DUR \
      --pre-js "window.__ready.then(()=>window.__start())" > "$T.log" 2>&1 ) || { tail -20 "$T.log"; exit 1; }
  python -I - "$T/frames" "$OUT/frames" $a $((b-a+1)) "$ROOT/plates" <<'EOF'
import sys, os, shutil, numpy as np
from PIL import Image
src, dst, a, n, pl = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
fr = sorted(os.listdir(src))
# the capture sometimes repeats its t=0 frame: drop frame 1 if it equals frame 2 (the clock starts after __ready)
if len(fr) > n:
    x, y = (np.asarray(Image.open(os.path.join(src, fr[k])).convert("L").resize((240, 135)), np.float32) for k in (0, 1))
    if np.abs(x - y).mean() < 0.5: fr = fr[1:]
for k, name in enumerate(fr[:n]): shutil.move(os.path.join(src, name), os.path.join(dst, f"{a + k + 1:04d}.png"))
print(f"chunk {a}: {min(n, len(fr))}/{n} frames")
EOF
  python -I -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$T"
done
