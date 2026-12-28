"""Pick the Cycles GPU backend this machine really has, and the denoiser that goes with it.

  from cycles_device import use_best_gpu
  backend, denoiser = use_best_gpu(scene)

Order: OPTIX, CUDA (NVIDIA), HIP (AMD), METAL (Apple), ONEAPI (Intel), then CPU. On an NVIDIA RTX card the result is the same
as before: OptiX devices only, OptiX denoiser. Everywhere else the denoiser is OpenImageDenoise.
Force one with the CYCLES_BACKEND environment variable, e.g. CYCLES_BACKEND=CPU.
"""
import bpy, os

BACKENDS = ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI")


def use_best_gpu(scene=None):
    scene = scene or bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    forced = os.environ.get("CYCLES_BACKEND", "").strip().upper()
    if forced and forced not in BACKENDS + ("CPU",):
        raise SystemExit(f"CYCLES_BACKEND={forced}: use one of {', '.join(BACKENDS)} or CPU")
    backend = "CPU"
    for name in (() if forced == "CPU" else (forced,) if forced else BACKENDS):
        try:
            prefs.compute_device_type = name   # TypeError: this Blender build has no such backend
        except TypeError:
            continue
        prefs.refresh_devices()
        if any(d.type == name for d in prefs.devices):
            backend = name
            break
    if forced and backend != forced:
        raise SystemExit(f"CYCLES_BACKEND={forced}: no such device on this computer")
    if backend == "CPU":
        prefs.compute_device_type = "NONE"
    for d in prefs.devices:
        d.use = d.type == backend
    scene.cycles.device = "CPU" if backend == "CPU" else "GPU"
    denoiser = "OPTIX" if backend == "OPTIX" else "OPENIMAGEDENOISE"
    if denoiser == "OPENIMAGEDENOISE":
        scene.cycles.denoising_use_gpu = backend != "CPU"
    print("CYCLES", backend, [d.name for d in prefs.devices if d.use], "| denoiser", denoiser, flush=True)
    return backend, denoiser
