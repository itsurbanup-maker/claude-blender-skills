#!/bin/bash
# Keeps a Mac or Linux PC awake until the final film exists (max 3 h). No settings are changed; ends by itself.
# On macOS render_all.sh already does this for itself; use this one when you start the render another way.
# A laptop still sleeps when you close the lid: leave it open and plugged in.
if [ -z "$STAY_AWAKE" ]; then
  export STAY_AWAKE=1
  if command -v caffeinate >/dev/null; then exec caffeinate -i bash "$0"; fi
  if command -v systemd-inhibit >/dev/null; then exec systemd-inhibit --what=idle:sleep --why="Blender render" bash "$0"; fi
  echo "neither caffeinate nor systemd-inhibit found: cannot keep this computer awake"; exit 1
fi
FINAL=~/blender-car-film/video/last_drive_home_FINAL.mp4
[ "${FILM_PCT:-100}" = 100 ] || FINAL=~/blender-car-film/video/last_drive_home_FINAL_$FILM_PCT.mp4
end=$(($(date +%s) + 3 * 3600))
while [ ! -f "$FINAL" ] && [ "$(date +%s)" -lt $end ]; do sleep 30; done
