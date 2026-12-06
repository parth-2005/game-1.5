"""blender -b --python Tools/ai/blender_preview.py -- IN_DIR OUT_DIR [suffix]  : workbench renders (vertex colours or texture) of every .glb/.fbx in IN_DIR, 2 angles each."""
import bpy, sys, os, glob, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; src, dst = a[0], a[1]; os.makedirs(dst, exist_ok=True)
for f in sorted(glob.glob(os.path.join(src, "*.glb")) + glob.glob(os.path.join(src, "*.fbx"))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.gltf(filepath=f) if f.endswith(".glb") else bpy.ops.import_scene.fbx(filepath=f))
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not objs: continue
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box: w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    ctr = (mn + mx) / 2; r = max((mx - mn).length, 0.01)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 512
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE' if "tex" in os.path.basename(f) or f.endswith(".fbx") else 'VERTEX'; sc.display.shading.show_shadows = False
    sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.6, 0.6, 0.62)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 1000
    for k, ang in enumerate((35, 215)):
        t = math.radians(ang); cam.location = ctr + Vector((math.sin(t) * r * 1.4, -math.cos(t) * r * 1.4, r * 0.55)); d = ctr - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = os.path.join(dst, os.path.splitext(os.path.basename(f))[0] + f"_{k}.png"); bpy.ops.render.render(write_still=True)
