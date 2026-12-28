#!/bin/bash
# macOS: keeps the display OFF whenever nobody has touched mouse/keyboard for 15 s, while the render goes on.
# Runs up to 10 hours. To stop early: create the file render/stop_guard. (Depending on your settings the Mac may lock when the display sleeps.)
[ "$(uname -s)" = Darwin ] || { echo "macOS only (Windows: screen_guard.ps1)"; exit 1; }
cd ~/blender-forest/render || exit 1
rm -f stop_guard
echo "guard started $(date)" > screen_guard.log
end=$(($(date +%s) + 36000))
while [ "$(date +%s)" -lt $end ] && [ ! -f stop_guard ]; do
  idle=$(ioreg -r -d 1 -c IOHIDSystem | awk '/"HIDIdleTime" =/ {print int($NF / 1000000000); exit}')   # seconds since the last input
  [ "${idle:-0}" -gt 15 ] && pmset displaysleepnow
  sleep 3
done
echo "guard stopped $(date)" >> screen_guard.log
