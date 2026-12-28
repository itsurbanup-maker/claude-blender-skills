"""Final render of the 19-32 s clip: 2560x1440, 128 samples + OpenImageDenoise (benchmarked:
no visible difference vs 256 samples, ~45% faster), motion blur on, PNG sequence.
Resumes after a power cut (frames already on disk are skipped).

  blender -b scene/forest.blend --python scripts/look.py --python scripts/render_final.py

Smaller machines: FINAL_WIDTH=1920 (default 2560), FINAL_SAMPLES (128), FINAL_TEXTURES=2048 (texture limit in px, default none).
Every width other than 2560 gets its own folder, so a resumed render never mixes sizes.
"""
import bpy, os, sys, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cycles_device import use_best_gpu

ROOT = os.path.join(os.path.expanduser("~"), "blender-forest")
WIDTH = int(os.environ.get("FINAL_WIDTH") or 2560)
SAMPLES = int(os.environ.get("FINAL_SAMPLES") or 128)
TEXTURES = os.environ.get("FINAL_TEXTURES") or ""
OUT = os.path.join(ROOT, "render", "final_2k" if WIDTH == 2560 else f"final_{WIDTH}")
try:
    k = ctypes.windll.kernel32
    k.SetPriorityClass(k.GetCurrentProcess(), 0x00004000)  # below normal: PC stays usable
except Exception:
    pass

sc = bpy.context.scene
backend, _ = use_best_gpu(sc)
cy = sc.cycles
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.01
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
try:
    cy.denoising_use_gpu = backend != "CPU"
    cy.denoising_prefilter = "ACCURATE"
    cy.denoising_quality = "HIGH"
except AttributeError:
    pass
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = WIDTH, round(WIDTH * 9 / 16), 100
sc.render.use_simplify = bool(TEXTURES)
if TEXTURES:
    cy.texture_limit_render = TEXTURES
sc.render.use_motion_blur = True
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16"
sc.render.use_overwrite = False
sc.render.use_placeholder = True
os.makedirs(OUT, exist_ok=True)
sc.render.filepath = os.path.join(OUT, "f####")
print("FINAL start", sc.frame_start, sc.frame_end, "->", OUT)
bpy.ops.render.render(animation=True)
print("FINAL DONE")
