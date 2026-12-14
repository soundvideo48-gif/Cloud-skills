#!/usr/bin/env bash
# Render svg/<name>.svg -> png/<name>.png (1080x1920) with headless Chromium/Chrome/Edge, 6 at a time.
#   bash render_png.sh <cache dir> [name ...]   (reads <cache>/svg, writes <cache>/png; no names = all)
if [ -x "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" ]; then
  BROWSER="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
else
  BROWSER="$(command -v chromium || command -v chromium-browser || command -v google-chrome || command -v microsoft-edge || true)"
fi
if [ -z "$BROWSER" ]; then
  echo "ERROR: No headless browser found (chromium, google-chrome, or msedge)." >&2
  exit 1
fi
cd "$1" || exit 1; shift
HERE="$(pwd -W 2>/dev/null || pwd)"
TMPDIR_BASE="$(cygpath -m "${TEMP:-/tmp}" 2>/dev/null || echo "${TMPDIR:-/tmp}")"
mkdir -p png
names=("$@"); [ ${#names[@]} -eq 0 ] && names=($(ls svg | sed 's/\.svg$//'))
one() { n=$1; rm -f "png/$n.png"
  URL="file:///$(python3 -I -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$HERE/svg/$n.svg" 2>/dev/null || python -I -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$HERE/svg/$n.svg")"
  "$BROWSER" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --user-data-dir="$TMPDIR_BASE/reel_best_browser/$n" --window-size=1080,1920 --screenshot="$HERE/png/$n.png" "$URL" >/dev/null 2>&1
  for i in $(seq 1 30); do [ -s "png/$n.png" ] && break; sleep 1; done; [ -s "png/$n.png" ] || echo "FAILED $n"; }
i=0; for n in "${names[@]}"; do one "$n" & i=$((i+1)); [ $((i % 6)) -eq 0 ] && wait; done; wait
echo "rendered $(ls png | wc -l) png"
