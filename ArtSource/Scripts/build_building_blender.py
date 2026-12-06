"""Merged-shell builder for the Indian-style kit v2.  blender -b --python ArtSource/Scripts/build_building_blender.py -- --layout L.json --out DIR [--id A-1001 --name building_s1]
Merges every architectural placement (walls, slabs, partitions, stairs, balconies, roofs, props) into ONE mesh with the building's palette applied; furniture and door leaves stay instanced in Unity.
Placement convention: Unity (x,y,z) == builder (x,z,y); Unity yaw theta == builder Z rotation -theta."""
import sys, os, json, time, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from g15bl import common, kit, kit_in
a = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--layout", required=True); ap.add_argument("--out", required=True); ap.add_argument("--id", default=None); ap.add_argument("--name", default=None); ap.add_argument("--exterior-only", action="store_true")
args = ap.parse_args(a); t0 = time.time(); lay = json.load(open(args.layout)); common.reset_scene()
CAT = {**kit.CATALOG, **kit_in.CATALOG_IN}
INTERIOR_FURN = lambda aid: aid.startswith("A-01") or aid == "A-0218" or aid == "A-0008"
EXTERIOR_ONLY = {"A-0201", "A-0202", "A-0203", "A-0204", "A-0205", "A-0206", "A-0207", "A-0208", "A-0209", "A-0210", "A-0211", "A-0212", "A-0213", "A-0214", "A-0215", "A-0216"}
objs = []; pal = dict(lay.get("palette", {}))
for i, pl in enumerate(lay["placements"]):
    aid = pl["asset"]
    if INTERIOR_FURN(aid): continue
    if args.exterior_only and aid not in EXTERIOR_ONLY: continue
    x, y, z = pl["pos"]
    if aid == "BLIND":
        m = common.Mesh(f"blind_{i}"); w, h, d = pl["size"]; m.box(0, 0, 0, w, d, h, "g15_plaster"); ob = m.finish(1.0)
        ob.location = (x, z, y); objs.append(ob); continue
    if aid not in CAT: print("unknown asset", aid); continue
    name, fn, params = CAT[aid]; p = dict(params); p.update(pal)
    if "roof_rise" in pl: p["rise"] = pl["roof_rise"]
    if "roof_span" in pl: p["span"] = pl["roof_span"]
    ob = (fn(p, lay["seed"]) if fn.__code__.co_argcount == 2 else fn(p, lay["seed"], common.rng(lay["seed"], aid)))[0][0]
    ob.name = f"{name}_{i}"; ob.location = (x, z, y); ob.rotation_euler = (0, 0, -math.radians(pl["yaw"])); objs.append(ob)
# weathering: grime run-off streaks under window sills and roof scuppers (alpha-blended decal quads inside the shell mesh)
import random as _r
_gr = _r.Random(lay["seed"] * 7919); decals = []
for i, pl in enumerate(lay["placements"]):
    aid = pl["asset"]; x, y, z = pl["pos"]
    if aid in ("A-0203", "A-0204") and not args.exterior_only or aid in ("A-0203", "A-0204"):
        m = common.Mesh(f"grime_{i}"); w = 1.1 + _gr.random() * 0.5; xc = 1.0 + (_gr.random() - 0.5) * 0.3; z0 = 0.9 if aid == "A-0203" else 1.1; m.quad_xz(xc - w / 2, max(0.1, z0 - 1.1 - _gr.random() * 0.4), xc + w / 2, z0 - 0.02, -0.215, "g15_in_grime"); ob = m.finish(1.0)
        ob.name = f"grime_{i}"; ob.location = (x, z, y); ob.rotation_euler = (0, 0, -math.radians(pl["yaw"])); decals.append(ob)
    elif aid == "A-0209" and _gr.random() < 0.7:
        m = common.Mesh(f"grime_{i}"); m.quad_xz(0.45, -2.2 - _gr.random() * 0.8, 1.35, -0.02, -0.125, "g15_in_grime"); ob = m.finish(1.0)
        ob.name = f"grime_{i}"; ob.location = (x, z, y); ob.rotation_euler = (0, 0, -math.radians(pl["yaw"])); decals.append(ob)
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
shell = bpy.context.view_layer.objects.active; shell.name = args.name or f"building_s{lay['seed']}"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
dec = None
if decals:   # weathering decals: one separate mesh (NO collider in Unity), same FBX
    bpy.ops.object.select_all(action='DESELECT')
    for o in decals: o.select_set(True)
    bpy.context.view_layer.objects.active = decals[0]; bpy.ops.object.join(); dec = bpy.context.view_layer.objects.active; dec.name = shell.name + "_decals"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
tb = common.stats([shell])["tris"]
bm = bmesh.new(); bm.from_mesh(shell.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(shell.data); bm.free(); shell.data.update()
st = common.stats([shell]); aid = args.id or f"A-{1000 + lay['seed']:04d}"
path = os.path.join(args.out, f"{aid}_{shell.name}.fbx"); common.export_fbx(path, [shell] + ([dec] if dec else []))
side = {"id": aid, "name": shell.name, "origin": "procedural", "generator": "ArtSource/Scripts/build_building_blender.py", "seed": lay["seed"], "params": {"layout": os.path.basename(args.layout), "kind": lay["kind"], "palette": pal},
        "stats": st, "lod_tris": [], "meta": {"tris_before_weld": tb, "merged_modules": len(objs)}, "problems": [], "fbx": os.path.basename(path)}
json.dump(side, open(os.path.join(args.out, f"{aid}_{shell.name}.json"), "w"), indent=2, sort_keys=True)
print(f"OK {aid} {shell.name} kind={lay['kind']} tris={st['tris']} (before weld {tb}) modules={len(objs)} materials={len(st['materials'])} in {time.time() - t0:.2f}s")
