#!/bin/bash
# Final render on macOS / Linux (render_final.cmd is the Windows one). Resumes after a power cut: run it again.
# Low priority so the computer stays usable; on macOS it also keeps the Mac awake (no settings changed).
. "$(dirname "$0")/render_env.sh"
cd "$ROOT" || exit 1
command -v "$BLENDER" >/dev/null || { echo "Blender not found: $BLENDER (set BLENDER=...)"; exit 1; }
mkdir -p "$FRAMES"
find "$FRAMES" -name '*.png' -size 0 -delete      # empty placeholder frames of an interrupted render
AWAKE=; command -v caffeinate >/dev/null && AWAKE="caffeinate -i"
echo "rendering ${FINAL_WIDTH} px wide -> $FRAMES   log: $ROOT/render/final_render.log"
$AWAKE nice -n 10 "$BLENDER" -b scene/forest.blend --python scripts/look.py --python scripts/render_final.py > render/final_render.log 2>&1
