#!/bin/bash
# Live render progress in the terminal (macOS / Linux version of progress.ps1). Ctrl+C does NOT stop the render.
# Rendering at another size: FILM_PCT=75 bash tools/progress.sh
ROOT=~/blender-car-film; FR=$ROOT/frames; FINAL=$ROOT/video/last_drive_home_FINAL.mp4
[ "${FILM_PCT:-100}" = 100 ] || { FR=$ROOT/frames_$FILM_PCT; FINAL=$ROOT/video/last_drive_home_FINAL_$FILM_PCT.mp4; }
t0=$(date +%s); n0=
while true; do
  # finished frame numbers, one per line (empty placeholder files do not count)
  done_list=$(find "$FR" -name 'f_*.png' -size +0 2>/dev/null | sed 's/.*f_0*\([0-9][0-9]*\)\.png$/\1/')
  n=$(printf '%s' "$done_list" | grep -c .); [ -n "$n0" ] || n0=$n
  clear; printf '  THE LAST DRIVE HOME  -  rendering 600 frames (30 fps)\n\n'
  while IFS='|' read -r name a b; do
    c=$(printf '%s\n' "$done_list" | awk -v a=$a -v b=$b '$1>=a && $1<=b && $1!="" {n++} END{print n+0}')
    tot=$((b - a + 1)); fill=$((30 * c / tot)); state=waiting
    if [ $c -eq $tot ]; then state="done"; elif [ $c -gt 0 ]; then state=RENDERING; fi
    printf '  %-18s [%s%s] %3d/%-3d %s\n' "$name" "$(printf '%*s' $fill '' | tr ' ' '#')" "$(printf '%*s' $((30 - fill)) '' | tr ' ' '.')" $c $tot $state
  done <<'SHOTS'
Shot 1  wide|1|91
Shot 2  headlight|92|151
Shot 3  wheel|152|211
Shot 4  driving|212|331
Shot 5  inside|332|436
Shot 6  house|437|600
SHOTS
  el=$(($(date +%s) - t0))
  if [ "$n" -gt "$n0" ]; then printf '\n  Total %d/600   about %d min left\n' "$n" $(((600 - n) * el / (n - n0) / 60))
  else printf '\n  Total %d/600   measuring speed...\n' "$n"; fi
  [ -f "$FINAL" ] && printf '\n  FINISHED: %s\n' "$FINAL"
  printf '\n  You can use the computer. Closing this window does not stop the render.\n'
  sleep 5
done
