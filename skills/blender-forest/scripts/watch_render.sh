#!/bin/bash
# Live progress for the final render on macOS / Linux: frames done, speed, time left. Ctrl+C does not stop the render.
. "$(dirname "$0")/render_env.sh"
mtime() { stat -c %Y "$1" 2>/dev/null || stat -f %m "$1"; }                       # GNU || BSD/macOS
clock() { date -d "@$1" +%H:%M 2>/dev/null || date -r "$1" +%H:%M; }
while true; do
  n=$(count_done); pct=$((100 * n / TOTAL)); fill=$((40 * n / TOTAL)); [ $fill -gt 40 ] && fill=40
  clear; printf '\n  FOREST CLIP - FINAL RENDER (%s px wide)\n  %s\n\n' "$FINAL_WIDTH" "$FRAMES"
  printf '  [%s%s] %d%%\n  Frames done : %d / %d\n' "$(printf '%*s' $fill '' | tr ' ' '#')" "$(printf '%*s' $((40 - fill)) '' | tr ' ' '.')" $pct "$n" $TOTAL
  if [ "$n" -ge 3 ]; then       # speed from the last 20 finished frames
    recent=$(find "$FRAMES" -name 'f*.png' -size +0 | while read -r f; do echo "$(mtime "$f") $f"; done | sort -n | tail -20)
    k=$(printf '%s\n' "$recent" | wc -l); first=$(printf '%s\n' "$recent" | head -1 | cut -d' ' -f1); last=$(printf '%s\n' "$recent" | tail -1 | cut -d' ' -f1)
    left=$(((TOTAL - n) * (last - first) / (k - 1)))
    printf '  Speed       : %s s per frame\n' "$(awk -v a="$first" -v b="$last" -v k="$k" 'BEGIN {printf "%.1f", (b - a) / (k - 1)}')"
    printf '  Time left   : %dh %02dm\n  Finishes at : %s\n' $((left / 3600)) $((left % 3600 / 60)) "$(clock $(($(date +%s) + left)))"
    printf '  Last frame  : %s\n' "$(printf '%s\n' "$recent" | tail -1 | sed 's/.*\///')"
  else echo "  Speed       : measuring... (first frame loads the forest)"; fi
  if [ "$n" -ge $TOTAL ]; then printf '\n  DONE - all frames rendered.\n'
  elif pgrep -f 'render_final\.py' >/dev/null; then echo "  Blender     : rendering"
  else printf '  Blender     : not running\n\n  Stopped? Run render_final.sh again; it resumes from the last frame.\n'; fi
  printf '\n  (this window only watches; closing it does not stop the render)\n'
  sleep 10
done
