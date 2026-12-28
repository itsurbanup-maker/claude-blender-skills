---
name: blender-ai-preview
description: See the finished look of a Blender shot before the long render - take the clay render (a video, a frame folder or one still), describe the final look in a prompt, and let NVIDIA Cosmos paint it over the same camera move and layout through its hosted trial API, so lighting, weather and material ideas can be compared in minutes instead of overnight. Use when someone has a clay / Workbench / viewport render and wants a quick look preview, a mood test, several look options for the same shot, or asks to "make the clay render look real" with Cosmos. Uploads media to NVIDIA, needs a free API key.
---

# AI look preview from a clay render

A clay render already has the camera, the timing and the layout. What it does not show is the look, and the look costs a night of
rendering to see. This skill sends the clay clip to **NVIDIA Cosmos3 Nano** as structure (its edges) plus a prompt for the look, and
gets back a short video with the same framing. It is a **preview for choosing a direction**, not a replacement for the render: objects can
drift, details are invented, and every result carries a SynthID watermark.

## Rules for Claude

- **Everything sent goes to NVIDIA.** Before the first upload tell the user exactly which clip and prompt leave the computer, and wait for
  a yes. Do not send footage of real people, client work under NDA, or models whose licence forbids it.
- Always run `--dry-run` first: it prepares the clip, saves the exact file that would be uploaded and prints the request. Nothing is sent.
- The key comes only from the `NVIDIA_API_KEY` environment variable. Never ask for it in the chat, never write it to a file or a command.
- The API is a **free, limited trial**, not a production service. One short 480p test first, then more. Never loop over many variants without asking.
- Do not send a job again after a timeout: the first one may still have run and used credits.
- There is no seed: the same request gives a different result each time. Keep every result you like.

## 0. Setup

- Python 3.8+ and `ffmpeg` / `ffprobe` on PATH. No Python packages, no GPU: it works the same on Windows, macOS and Linux.
- A key from https://build.nvidia.com/settings. Set it yourself, in your own terminal:
  `export NVIDIA_API_KEY=...` (macOS / Linux) or `$env:NVIDIA_API_KEY = "..."` (PowerShell).
- The network must allow `ai.api.nvidia.com`.

## 1. Make the clay render

Any clay, Workbench or viewport render works. The other skills in this repo have one ready:

| Skill | Script | Output |
|---|---|---|
| `blender-forest` | `scripts/render_clay.py` (`-- --test` for one frame) | `~/blender-forest/render/clay/c####.png`, 30 fps |
| `blender-car-film` | `scripts/render_clay.py`, then render with `-a` | `~/blender-car-film/frames_clay4/c_####.png`, 30 fps |

Clear outlines matter: they are what Cosmos follows. Turn cavity or outlines on if the clay looks flat, turn motion blur off.

## 2. Dry run

```bash
python scripts/ai_preview.py ~/blender-forest/render/clay --fps 30 --start 1 --frames 121 --out previews/forest_dawn.mp4 --dry-run \
  --prompt "A sports car drives through a dense pine forest at dawn, low sun through the trees, light fog, wet gravel, 35mm film, photorealistic"
```

Check `previews/forest_dawn_input.mp4`: that is what would be uploaded. The input can be a video, a folder with a numbered sequence (it stops
at the first missing or empty frame), or one still.

## 3. Send it

The same command without `--dry-run`. The script asks before uploading; `--yes` skips the question once the user has agreed.
The result is an MP4 with a VP9 track. If a player cannot open it, add `--h264` for a second, converted file.

**One still:** `python scripts/ai_preview.py still.png --prompt "..." --out previews/still.mp4`. The structure controls only take video, so the
still is held for 25 frames, and `previews/still.png` is taken from the result.

## 4. Steer it

| Option | Use it when |
|---|---|
| `--control edge` (default) | the layout must stay: buildings, cars, camera |
| `--control blur` | only the big shapes and tones matter, more freedom in the details |
| `--control edge+blur` | the look drifts away from the scene |
| `--strength 0-10` | raise it if it ignores the clay, lower it if it looks like painted clay (API default 1.5) |
| `--negative "..."` | something keeps showing up |
| `--tier 480` (default), `720`, `256` | 480 for ideas, 720 for the one you chose |
| `--frames`, `--start` | at least 25 frames; at most 397 / 297 / 197 at 256 / 480 / 720 |
| `--fit pad` (default), `crop` | formats other than 16:9, 4:3, 1:1, 3:4, 9:16: black bars or cropped |

Prompt: subject and action, materials, light (time of day, direction, colour), weather, lens or film look. Describe the finished picture, do not
mention clay or Blender.

## 5. Back to Blender

Put 2-3 previews side by side, let the user choose, then write down what makes it work as numbers for the scene: sun angle and colour
temperature, fog density, wetness, exposure. Build **that** in Blender with the lighting steps of the other skills. The final film is still the real
render: the preview only told you which one is worth the night.

## When it fails

| Message | Meaning |
|---|---|
| HTTP 401 / 403 | wrong or expired key, or no access to the model |
| HTTP 402 / 429 | trial credits used up / too many requests: wait |
| HTTP 422 | invalid request, or the safety screening refused the clip or the prompt: read the message |
| HTTP 202 | the service queued the job; the script does not poll, keep the request id it prints |

What is tested: preparing clips, the request against NVIDIA's published schema, and the answer handling against a local mock server.
The request format was read from the model page (https://build.nvidia.com/nvidia/cosmos3-nano); if the service changes, that page wins.

License: MIT.
