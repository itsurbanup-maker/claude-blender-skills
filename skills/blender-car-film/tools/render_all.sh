#!/bin/bash
# Renders all remaining shots one by one, encodes each shot + the full film. Resumable: rerun after a power cut.
# Works in Git Bash (Windows), macOS and Linux. Set BLENDER=/path/to/blender if it is installed somewhere else.
# Smaller GPU or laptop: FILM_PCT=75 bash tools/render_all.sh  -> 1920x804, frames in frames_75/ (50 also works).
export LC_ALL=C
cd ~/blender-car-film || exit 1
mkdir -p build video
export FILM_PCT=${FILM_PCT:-100}
FR=frames; FINAL=video/last_drive_home_FINAL.mp4
[ "$FILM_PCT" = 100 ] || { FR=frames_$FILM_PCT; FINAL=video/last_drive_home_FINAL_$FILM_PCT.mp4; }
mkdir -p "$FR"
case "$(uname -s)" in
  Darwin) B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
          caffeinate -i -w $$ & ;;                     # no idle sleep while this script runs; settings are not changed
  Linux)  B=${BLENDER:-blender} ;;
  *)      B=${BLENDER:-"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"} ;;
esac
command -v "$B" >/dev/null || { echo "Blender not found: $B (set BLENDER=...)"; exit 1; }
p() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else echo "$1"; fi; }
other_render() { # true while another background Blender is rendering
  if command -v powershell >/dev/null; then
    powershell -NoProfile -c "if (Get-CimInstance Win32_Process -Filter \"Name='blender.exe'\" | ?{ \$_.CommandLine -match ' -b ' }) { exit 0 } else { exit 1 }"
  else ps -axo command= | grep -E '^[^ ]*[Bb]lender( .*)? (-b|--background)( |$)' >/dev/null; fi
}
LOG=build/render_all.log
# wait for any other background Blender render to finish (GPU is shared)
while other_render; do sleep 20; done
enc() { # name first last
  local n=$1 s=$2 e=$3; local cnt=$((e - s + 1)); local off=$(awk -v n=$((s - 1)) 'BEGIN {printf "%.6f", n / 30}'); local dur=$(awk -v n=$cnt 'BEGIN {printf "%.6f", n / 30}')
  ffmpeg -v error -y -framerate 30 -start_number $s -i $FR/f_%04d.png -ss $off -i audio/mix.wav -frames:v $cnt -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -t $dur video/$n.mp4
}
for spec in "shot3 152 211" "shot4 212 331" "shot5 332 436" "shot6 437 600"; do
  set -- $spec
  echo "$(date +%T) start $1 ($2-$3)" >> $LOG
  find $FR -name 'f_*.png' -size 0 -delete             # empty placeholders of an interrupted render, or it would skip them
  "$B" -b "$(p last_drive_home.blend)" --python "$(p build/render_frames.py)" -s $2 -e $3 -a > build/$1.log 2>&1
  echo "$(date +%T) rendered $1: $(ls $FR | wc -l) frames total" >> $LOG
  enc $1 $2 $3 && echo "$(date +%T) encoded video/$1.mp4" >> $LOG
done
# full film: fade in from black, fade out at the end
ffmpeg -v error -y -framerate 30 -start_number 1 -i $FR/f_%04d.png -i audio/mix.wav -frames:v 600 \
  -vf "fade=t=in:st=0:d=0.6,fade=t=out:st=19.0:d=1.0" -af "afade=t=in:d=0.6,afade=t=out:st=19.0:d=1.0" \
  -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -c:a aac -b:a 320k -t 20 $FINAL \
  && echo "$(date +%T) FINAL $FINAL" >> $LOG
