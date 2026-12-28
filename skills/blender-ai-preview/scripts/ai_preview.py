#!/usr/bin/env python3
"""Clay render -> look preview with NVIDIA Cosmos3 Nano (hosted trial API). Python 3.8+ standard library + ffmpeg/ffprobe.

  python ai_preview.py <clip.mp4 | still.png | folder of frames> --prompt "..." --dry-run     # prepare + show the request, send nothing
  python ai_preview.py <clip.mp4 | still.png | folder of frames> --prompt "..." --out look.mp4

The clay clip goes in as the structure (edges and/or blur derived from it), the prompt describes the final look, so the camera move and
the layout stay yours. A still is held for 25 frames, because the structure controls only take video; you also get a still back.

WITHOUT --dry-run THE PREPARED CLIP AND THE PROMPT ARE UPLOADED TO NVIDIA. The script asks first (--yes skips the question).
Key: environment variable NVIDIA_API_KEY only (free at https://build.nvidia.com/settings, limited trial). Never pass it as an argument.
"""
import argparse, base64, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from fractions import Fraction

URL = "https://ai.api.nvidia.com/v1/cosmos/nvidia/cosmos3-nano"
KEY_VAR = "NVIDIA_API_KEY"
MAX_FRAMES = {"256": 397, "480": 297, "720": 197}      # API limits per resolution tier
MIN_FRAMES = 25
MAX_REFERENCE = 100_000_000                            # characters of base64 the API accepts for a video
ASPECTS = {"16_9": 16 / 9, "4_3": 4 / 3, "1_1": 1.0, "3_4": 3 / 4, "9_16": 9 / 16}
IMAGES = (".png", ".jpg", ".jpeg", ".webp")
VIDEOS = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v")


def die(msg):
    sys.exit("ERROR: " + msg)


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    if r.returncode:
        die(f"{cmd[0]} failed:\n{r.stderr.strip()[-1500:]}")
    return r.stdout


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
               "stream=width,height,avg_frame_rate,nb_read_packets", "-of", "json", path])
    streams = json.loads(out).get("streams")
    if not streams:
        die(f"no video or image in {path}")
    s = streams[0]
    try:
        fps = float(Fraction(s.get("avg_frame_rate") or "0"))
    except ZeroDivisionError:
        fps = 0.0
    return s["width"], s["height"], fps, int(s.get("nb_read_packets") or 0)


def find_sequence(folder):
    """The longest numbered image sequence in a folder (a stray test_f0200.png next to c0001.png is ignored)."""
    groups = {}
    for name in os.listdir(folder):
        m = re.match(r"(.*?)(\d+)(\.\w+)$", name)
        if m and m.group(3).lower() in IMAGES and not name.startswith("."):
            groups.setdefault((m.group(1), len(m.group(2)), m.group(3)), []).append(int(m.group(2)))
    if not groups:
        die(f"no numbered image sequence in {folder}")
    (prefix, width, ext), nums = max(groups.items(), key=lambda g: len(g[1]))
    return prefix, width, ext, sorted(nums)


def source(args):
    """-> ffmpeg input arguments, width, height, fps, frames available, description, is_still"""
    path = args.input
    if os.path.isdir(path):
        prefix, digits, ext, nums = find_sequence(path)
        first = nums[0] if args.start is None else args.start
        if first not in nums:
            die(f"frame {first} is not in the sequence ({nums[0]}-{nums[-1]})")
        name = lambda n: os.path.join(path, f"{prefix}{n:0{digits}d}{ext}")
        have, count = set(nums), 0
        while first + count in have:
            if os.path.getsize(name(first + count)) == 0:
                break                                          # empty placeholder: not rendered yet
            count += 1
        if not count:
            die(f"{name(first)} is an empty placeholder, that frame is not rendered yet")
        if first + count <= nums[-1]:
            print(f"note: the sequence stops at a missing or empty frame ({first + count}); using the {count} frames before it")
        w, h, _, _ = probe(name(first))
        pattern = os.path.join(path.replace("%", "%%"), f"{prefix.replace('%', '%%')}%0{digits}d{ext}")
        fps = args.fps or 24.0
        return ["-framerate", f"{fps:g}", "-start_number", str(first), "-i", pattern], w, h, fps, count, f"sequence from frame {first}", False
    if not os.path.isfile(path):
        die(f"not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGES:
        w, h, _, _ = probe(path)
        fps = args.fps or 24.0
        return ["-loop", "1", "-framerate", f"{fps:g}", "-i", path], w, h, fps, MIN_FRAMES, "still, held for 25 frames", True
    if ext not in VIDEOS:
        die(f"unknown file type {ext}: give a video, an image or a folder of frames")
    w, h, src_fps, count = probe(path)
    src_fps = src_fps or 24.0
    fps = args.fps or min(60.0, max(1.0, src_fps))
    start = args.start or 0
    if not 0 <= start < count:
        die(f"--start {start}: the video has {count} frames")
    count = max(1, int((count - start) * fps / src_fps))
    return ["-ss", f"{start / src_fps:.6f}", "-i", path], w, h, fps, count, f"video from frame {start}", False


def prepare(args, tmp):
    inp, w, h, fps, available, what, still = source(args)
    if not 1 <= fps <= 60:
        die("--fps must be 1-60")
    tier = args.tier
    aspect = args.aspect or min(ASPECTS, key=lambda a: abs(ASPECTS[a] / (w / h) - 1))
    limit = MAX_FRAMES[tier]
    if args.frames and not MIN_FRAMES <= args.frames <= limit:
        die(f"--frames must be {MIN_FRAMES}-{limit} at {tier}p")
    frames = MIN_FRAMES if still else args.frames or max(MIN_FRAMES, min(available, 121, limit))
    if not still and available > frames:
        print(f"note: using {frames} of {available} frames (see --start and --frames; at most {limit} at {tier}p)")
    if available < frames:
        print(f"note: only {available} frames, the last one is held up to {frames}")
    # exact canvas for the chosen aspect; the short side is the tier
    r = ASPECTS[aspect]
    side = int(tier)
    cw, ch = (2 * round(side * r / 2), side) if r >= 1 else (side, 2 * round(side / r / 2))
    if args.fit == "crop":
        vf = f"scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch}"
    else:
        vf = f"scale={cw}:{ch}:force_original_aspect_ratio=decrease,pad={cw}:{ch}:(ow-iw)/2:(oh-ih)/2"
    if abs(r / (w / h) - 1) > 0.02:
        print(f"note: {w}x{h} is not {aspect.replace('_', ':')}, so it is " + ("cropped (--fit pad keeps everything)" if args.fit == "crop"
              else "sent with black bars (--fit crop fills the frame)"))
    vf += f",fps={fps:g},tpad=stop_mode=clone:stop={frames},format=yuv420p"
    clip = os.path.join(tmp, "clay_input.mp4")
    run(["ffmpeg", "-v", "error", "-y", *inp, "-vf", vf, "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "slow",
         "-crf", "16", "-map_metadata", "-1", "-movflags", "+faststart", clip])
    pw, ph, _, got = probe(clip)
    if got != frames:
        die(f"prepared clip has {got} frames instead of {frames}")
    print(f"input  : {what}, {w}x{h}\nclip   : {pw}x{ph}, {frames} frames at {fps:g} fps = {frames / fps:.1f} s, {os.path.getsize(clip) / 1e6:.2f} MB")
    return clip, still, fps, frames, f"{tier}_{aspect}"


def build_request(args, clip, fps, frames, resolution):
    with open(clip, "rb") as f:
        ref = "data:video/mp4;base64," + base64.b64encode(f.read()).decode()
    if len(ref) > MAX_REFERENCE:
        die("the clip is too big for the API (100 MB of base64): use fewer frames or a lower --tier")
    controls = args.control.split("+")
    transfer = {c: True for c in controls}
    transfer["num_video_frames_per_chunk"] = min(93, frames)          # 93 = the API default
    if args.strength is not None:
        transfer["control_guidance"] = args.strength
    req = {"model_mode": "video2video", "prompt": args.prompt, "input_reference": ref, "resolution": resolution,
           "num_frames": frames, "fps": round(fps, 3), "num_inference_steps": args.steps, "transfer": transfer}
    if args.negative:
        req["negative_prompt"] = args.negative
    return req


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):          # never carry the key to another address
        return None


def send(req, key, timeout):
    r = urllib.request.Request(URL, data=json.dumps(req).encode(), method="POST", headers={
        "Authorization": "Bearer " + key, "Accept": "application/json", "Content-Type": "application/json"})
    hints = {401: f"the key in {KEY_VAR} is wrong or expired", 402: "trial credits used up", 403: "this key has no access to the model",
             422: "invalid request, or refused by the safety screening (read the message)", 429: "rate limit of the trial: wait and try again"}
    try:
        with urllib.request.build_opener(NoRedirect).open(r, timeout=timeout) as resp:
            status, headers, body = resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")[:1500]
        die(f"HTTP {e.code}: {hints.get(e.code, 'the service answered with an error')}\n{text}")
    except (urllib.error.URLError, OSError) as e:     # OSError covers a timeout while reading
        die(f"no answer: {e}\nIf this was a timeout, the job may still have run and used trial credits. Not sent again automatically.")
    if status != 200:
        ids = {k: v for k, v in headers.items() if "reqid" in k.lower() or "request-id" in k.lower()}
        die(f"HTTP {status}: not finished yet, and this script does not poll. Keep the request id: {ids}\n{body[:500]!r}")
    return json.loads(body)


def main():
    p = argparse.ArgumentParser(description="Clay render -> look preview with NVIDIA Cosmos. Uploads the clip to NVIDIA unless --dry-run.")
    p.add_argument("input", help="clay video, clay still, or folder with a numbered frame sequence")
    p.add_argument("--prompt", required=True, help="the finished look: subject, materials, light, weather, lens")
    p.add_argument("--negative", help="what to avoid")
    p.add_argument("--out", default="ai_preview.mp4", help="output .mp4 (default ai_preview.mp4)")
    p.add_argument("--control", choices=("edge", "blur", "edge+blur"), default="edge",
                   help="edge = keep outlines (default), blur = keep big shapes and tones, more freedom")
    p.add_argument("--strength", type=float, help="how strictly to follow the clay, 0-10 (API default 1.5)")
    p.add_argument("--tier", choices=tuple(MAX_FRAMES), default="480", help="resolution (default 480, cheapest useful one)")
    p.add_argument("--aspect", choices=tuple(ASPECTS), help="default: the closest to the input")
    p.add_argument("--fit", choices=("pad", "crop"), default="pad", help="other aspect ratios: black bars (default) or crop")
    p.add_argument("--start", type=int, help="first frame: frame number of a sequence, 0-based index in a video")
    p.add_argument("--frames", type=int, help="number of frames, 25 or more (default: all, at most 121)")
    p.add_argument("--fps", type=float, help="default: the video's own, 24 for sequences")
    p.add_argument("--steps", type=int, default=50, help="1-100 (default 50)")
    p.add_argument("--timeout", type=int, default=1200, help="seconds to wait for the answer (default 1200)")
    p.add_argument("--h264", action="store_true", help="also write <out>_h264.mp4 for players that cannot open VP9")
    p.add_argument("--dry-run", action="store_true", help="prepare the clip and print the request; nothing is sent, no key needed")
    p.add_argument("--yes", action="store_true", help="do not ask before uploading")
    args = p.parse_args()
    if not args.prompt.strip() or len(args.prompt) > 20000:
        die("--prompt must be 1-20000 characters")
    if args.strength is not None and not 0 <= args.strength <= 10:
        die("--strength must be 0-10")
    if not 1 <= args.steps <= 100:
        die("--steps must be 1-100")
    if not args.out.lower().endswith(".mp4"):
        die("--out must end in .mp4")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            die(f"{tool} not found on PATH")
    key = os.environ.get(KEY_VAR, "").strip()
    base = os.path.splitext(args.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        clip, still, fps, frames, resolution = prepare(args, tmp)
        req = build_request(args, clip, fps, frames, resolution)
        if args.dry_run:
            kept = base + "_input.mp4"
            shutil.copy(clip, kept)
            shown = dict(req, input_reference=f"{req['input_reference'][:40]}... ({len(req['input_reference'])} characters)")
            print(f"\nDRY RUN - nothing was sent. This would be uploaded to NVIDIA: {kept}\n\nPOST {URL}")
            print(f"Authorization: Bearer ${KEY_VAR} ({'set' if key else 'NOT set'})\nAccept: application/json\nContent-Type: application/json\n")
            print(json.dumps(shown, indent=2, ensure_ascii=False))
            return
        if not key:
            die(f"set {KEY_VAR} first (free key: https://build.nvidia.com/settings), or use --dry-run")
        if not args.yes:
            if not sys.stdin.isatty():
                die("this uploads the clip and the prompt to NVIDIA. Check with --dry-run, then add --yes")
            if input("Upload this clip and the prompt to NVIDIA? [y/N] ").strip().lower() not in ("y", "yes"):
                sys.exit("cancelled, nothing was sent")
        print("sending... this can take several minutes", flush=True)
        t = time.time()
        res = send(req, key, args.timeout)
    if not res.get("b64_video"):
        die(f"the answer has no video: {str(res)[:500]}")
    with open(args.out, "wb") as f:
        f.write(base64.b64decode(res["b64_video"]))
    print(f"done in {time.time() - t:.0f} s: {args.out}")
    if args.h264:
        run(["ffmpeg", "-v", "error", "-y", "-i", args.out, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", base + "_h264.mp4"])
        print("also  :", base + "_h264.mp4")
    if still:
        run(["ffmpeg", "-v", "error", "-y", "-i", args.out, "-vf", "select=eq(n\\,12)", "-frames:v", "1", "-update", "1", base + ".png"])
        print("still :", base + ".png")


if __name__ == "__main__":
    main()
