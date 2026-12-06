"""Route B: assemble the static architecture of a layout JSON into ONE merged Blender mesh (welded verts), export FBX + sidecar.
blender -b --python ArtSource/Scripts/build_house_blender.py -- --layout ArtSource/layouts/house_01.json --out Assets/Game15/Generated/Models --seed 1
Furniture and doors stay instanced prefabs (shared with route A). Placement convention: Unity (x,y,z) == builder (x,z,y); Unity yaw theta == builder Z rotation -theta."""
import sys, os, json, time, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix
from g15bl import common, kit

ARCH = {"A-0001", "A-0002", "A-0003", "A-0004", "A-0005", "A-0006", "A-0007", "A-0009", "A-0010", "A-0011", "A-0012"}
EXTERIOR = {"A-0001", "A-0002", "A-0003", "A-0004", "A-0006", "A-0012"}   # perimeter walls, corners, bands, roof (no slabs, partitions, stairs)
a = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--layout", required=True); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--id", default="A-0050"); ap.add_argument("--name", default="house_shell"); ap.add_argument("--exterior-only", action="store_true")
args = ap.parse_args(a)
t0 = time.time(); lay = json.load(open(args.layout)); common.reset_scene(); objs = []
for i, pl in enumerate(lay["placements"]):
    if pl["asset"] not in (EXTERIOR if args.exterior_only else ARCH): continue
    name, fn, params = kit.CATALOG[pl["asset"]]
    ob = fn(dict(params), args.seed)[0][0]; ob.name = f"{name}_{i}"
    x, y, z = pl["pos"]; ob.location = (x, z, y); ob.rotation_euler = (0, 0, -math.radians(pl["yaw"]))
    sx, sy, sz = 1.0, pl.get("roof_span", 8.0) / 8.0 if pl.get("roof_span") else 1.0, (pl["roof_rise"] / 2.4 if pl.get("roof_rise") else 1.0)
    ob.scale = (sx, sy, sz); objs.append(ob)
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
shell = bpy.context.view_layer.objects.active; shell.name = args.name
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
tris_before = common.stats([shell])["tris"]
bm = bmesh.new(); bm.from_mesh(shell.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(shell.data); bm.free(); shell.data.update()
st = common.stats([shell]); aid = args.id
path = os.path.join(args.out, f"{aid}_{args.name}.fbx"); common.export_fbx(path, [shell])
side = {"id": aid, "name": args.name, "origin": "procedural", "generator": "ArtSource/Scripts/build_house_blender.py", "seed": args.seed, "params": {"layout": os.path.basename(args.layout)},
        "stats": st, "lod_tris": [], "meta": {"tris_before_weld": tris_before, "merged_modules": len(objs)}, "problems": [], "fbx": os.path.basename(path)}
json.dump(side, open(os.path.join(args.out, f"{aid}_{args.name}.json"), "w"), indent=2, sort_keys=True)
print(f"OK {aid} {args.name} tris={st['tris']} (before weld {tris_before}) modules={len(objs)} in {time.time() - t0:.2f}s")
