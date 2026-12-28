# shellcheck shell=bash disable=SC2034
# Shared settings of render_final.sh, watch_render.sh and stay_awake_encode.sh (they source this file).
# macOS default = the Mac profile: 1920x1080 and textures limited to 2048 px. Elsewhere: 2560x1440, full textures (as render_final.cmd).
# Override by setting the variables yourself, the same way for all three scripts: FINAL_WIDTH=2560 FINAL_TEXTURES=OFF bash scripts/...
export LC_ALL=C
ROOT=~/blender-forest
if [ "$(uname -s)" = Darwin ]; then
  : "${FINAL_WIDTH:=1920}" "${FINAL_TEXTURES:=2048}" "${BLENDER:=/Applications/Blender.app/Contents/MacOS/Blender}"
else
  : "${FINAL_WIDTH:=2560}" "${FINAL_TEXTURES:=}" "${BLENDER:=blender}"
fi
export FINAL_WIDTH FINAL_TEXTURES
TOTAL=390
if [ "$FINAL_WIDTH" = 2560 ]; then FRAMES=$ROOT/render/final_2k; else FRAMES=$ROOT/render/final_$FINAL_WIDTH; fi   # same rule as render_final.py
rendering() { ps -axo command= | grep -E '^[^ ]*[Bb]lender .*render_final\.py' >/dev/null; }     # is the final render running?
count_done() { find "$FRAMES" -name 'f*.png' -size +0 2>/dev/null | wc -l | tr -d ' '; }
