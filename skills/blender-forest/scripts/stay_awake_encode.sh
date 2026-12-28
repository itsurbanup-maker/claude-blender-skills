#!/bin/bash
# macOS / Linux: keeps the computer awake (no settings changed) while the final render runs, then makes the MP4.
# Start it after render_final.sh. A laptop still sleeps when you close the lid: leave it open and plugged in.
if [ -z "$STAY_AWAKE" ]; then
  export STAY_AWAKE=1
  if command -v caffeinate >/dev/null; then exec caffeinate -i bash "$0"; fi
  if command -v systemd-inhibit >/dev/null; then exec systemd-inhibit --what=idle:sleep --why="Blender render" bash "$0"; fi
  echo "neither caffeinate nor systemd-inhibit found: waiting for the render, but the computer may go to sleep"
fi
. "$(dirname "$0")/render_env.sh"
LOG=$ROOT/render/stay_awake.log
echo "started $(date)" > "$LOG"
while pgrep -f 'render_final\.py' >/dev/null; do sleep 60; done
n=$(count_done)
echo "render ended $(date), frames $n" >> "$LOG"
if [ "$n" -ge $TOTAL ]; then
  out="$ROOT/render/forest_car_19-32s_$([ "$FINAL_WIDTH" = 2560 ] && echo 2K || echo "$FINAL_WIDTH").mp4"
  ffmpeg -loglevel error -y -framerate 30 -i "$FRAMES/f%04d.png" -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$out" \
    && echo "mp4 done $(date): $out" | tee -a "$LOG"
else
  echo "only $n of $TOTAL frames: no MP4 made" | tee -a "$LOG"
fi
