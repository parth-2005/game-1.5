"""Licensed (Poly Haven CC0) glTF -> pipeline-ready FBX with LODs + sidecar. blender -b --python Tools/ai/blender_import_licensed.py -- --gltf X.gltf --id A-3401 --name oil_drum_PH --out DIR [--height 0.9]"""
import bpy, sys, os, json, time, math, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArtSource", "Scripts"))
from g15bl import common
from mathutils import Matrix, Vector
ap = argparse.ArgumentParser(); ap.add_argument("--gltf", required=True); ap.add_argument("--id", required=True); ap.add_argument("--name", required=True); ap.add_argument("--out", required=True); ap.add_argument("--height", type=float, default=0)
ap.add_argument("--source", default=""); args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:]); t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=args.gltf)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; ob.name = args.name; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = ob.data; src_tris = len(me.polygons)
zs = [v.co.z for v in me.vertices]; h = max(zs) - min(zs)
if args.height > 0: me.transform(Matrix.Scale(args.height / h, 4))
mn = Vector((min(v.co.x for v in me.vertices), min(v.co.y for v in me.vertices), min(v.co.z for v in me.vertices))); mx = Vector((max(v.co.x for v in me.vertices), max(v.co.y for v in me.vertices), max(v.co.z for v in me.vertices)))
me.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))); me.update()
mat_name = f"g15_lic_{args.name}"
for m in me.materials: m.name = mat_name
ob.name = args.name + "_LOD0"; exp = [ob]
for i, r in enumerate((0.5, 0.2), 1): exp.append(common.decimate_copy(ob, r, f"{args.name}_LOD{i}"))
lods = [len(o.data.polygons) for o in exp]; st = common.stats([ob]); path = os.path.join(args.out, f"{args.id}_{args.name}.fbx"); os.makedirs(args.out, exist_ok=True)
common.export_fbx(path, exp)
try:
    bpy.ops.object.select_all(action='DESELECT'); exp[0].select_set(True); bpy.context.view_layer.objects.active = exp[0]
    bpy.ops.wm.obj_export(filepath=path.replace(".fbx", "_lod0.obj"), export_selected_objects=True, forward_axis='Y', up_axis='Z', export_materials=False)
except Exception as _e: print("obj export failed", _e)
json.dump({"id": args.id, "name": args.name, "origin": "downloaded", "generator": "Tools/ai/blender_import_licensed.py", "seed": 0, "params": {"source": args.source}, "stats": st, "lod_tris": lods,
           "meta": {"source_tris": src_tris, "seconds": round(time.time() - t0, 2), "material": mat_name}, "problems": [], "fbx": os.path.basename(path)}, open(os.path.join(args.out, f"{args.id}_{args.name}.json"), "w"), indent=2, sort_keys=True)
print(f"OK {args.id} {args.name} src={src_tris} -> {lods} tris size={[round(x,2) for x in st['size']]} {time.time()-t0:.1f}s")
