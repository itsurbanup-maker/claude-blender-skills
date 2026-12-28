import bpy, os
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
sc.render.use_overwrite = False; sc.render.use_placeholder = True   # resumable after power cut
# FILM_PCT=75 -> 1920x804 instead of 2560x1072 (smaller GPUs, laptops). Its own folder, so sizes never mix when you resume.
pct = int(os.environ.get("FILM_PCT") or 100)
if pct != 100: sc.render.resolution_percentage = pct
sc.render.filepath = os.path.expanduser("~/blender-car-film/%s/f_####" % ("frames" if pct == 100 else "frames_%d" % pct))
