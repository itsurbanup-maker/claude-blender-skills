#!/bin/bash
# Render progress in the terminal (macOS / Linux version of render_window.ps1): reads render/status.json written by the render scripts.
# Shows job, progress bar, current item, time per frame, finish time and the last finished image. Ctrl+C does NOT stop the render.
STATUS="${FILM_ROOT:-$HOME/blender-film}/render/status.json"
exec python3 - "$STATUS" <<'PY'
import json, sys, time
path = sys.argv[1]
try:
    while True:
        try:
            s = json.load(open(path))
        except (OSError, ValueError):          # not started yet, or read in the middle of a write
            print("\033[2J\033[H  waiting for", path, flush=True); time.sleep(2); continue
        done, total, avg = s.get("done", 0), s.get("total", 0), s.get("avg")
        p = done / total if total else 0
        lines = [s.get("title") or "FINAL RENDER", s.get("job", ""), "",
                 f"[{'#' * int(40 * p):.<40}] {100 * p:.0f}%   {done} / {total}", ""]
        if total and done >= total:
            lines.append("Finished")
        else:
            lines.append(f"Now: {s.get('current', '')}")
            if avg:
                left = (total - done) * avg
                lines.append(f"{avg:.0f} s per image    about {left / 60:.0f} min left    done ~{time.strftime('%H:%M', time.localtime(time.time() + left))}")
            else:
                lines.append("Measuring speed...")
        lines += ["", f"Last image: {s.get('last') or '-'}", "", "You can use the computer. Closing this window does not stop the render."]
        print("\033[2J\033[H\n" + "\n".join("  " + l for l in lines), flush=True)
        if total and done >= total:
            break
        time.sleep(2)
except KeyboardInterrupt:
    print()
PY
