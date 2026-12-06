"""Blender->FBX->Blender round trip (original-E1 gap G-b, geometry part): re-import exported FBX files and compare triangle counts + bounding-box sizes with the sidecar stats written at export.
blender -b --python Tools/Validation/roundtrip_check.py -- OUT.json"""
import bpy, sys, json, glob, os, math
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]; MD = "Assets/Game15/Generated/Models"; res = []
files = sorted(glob.glob(f"{MD}/A-*.fbx")); sel = [f for f in files if any(k in f for k in ("A-0001", "A-0007", "A-0103", "A-0201", "A-0203", "A-0208", "A-0209", "A-1004", "A-1009", "A-2005", "A-3001", "A-3201", "A-3401", "A-3403"))]
for f in sel:
    side = json.load(open(f.replace(".fbx", ".json"))); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.split(".")[0].endswith(("_LOD1", "_LOD2", "_decals"))]
    tris = 0; mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in meshes:
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        for c in o.bound_box: w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    size = sorted((mx - mn)[:]); want = sorted(side["stats"]["size"]); st = side["stats"]["tris"]
    res.append({"file": os.path.basename(f), "tris_exported": st, "tris_reimported": tris, "tris_match": abs(tris - st) <= max(2, 0.01 * st), "size_reimported": [round(x, 3) for x in size], "size_expected": [round(x, 3) for x in want], "size_match": all(abs(a - b) < 0.02 * max(b, 1) + 0.01 for a, b in zip(size, want))})
json.dump(res, open(out, "w"), indent=1); ok = sum(1 for r in res if r["tris_match"] and r["size_match"]); print(f"ROUNDTRIP {ok}/{len(res)} files match (tris within 1%, size within 2%)")
for r in res:
    if not (r["tris_match"] and r["size_match"]): print("  MISMATCH", r)
