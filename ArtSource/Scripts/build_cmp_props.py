"""blender -b --python ArtSource/Scripts/build_cmp_props.py -- --out DIR : routes A and B for the comparison pool (timed per asset: this is the 'automated generation time')."""
import sys, os, json, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from g15bl import common, props_cmp
ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
for aid, (name, fn) in props_cmp.CMP.items():
    t0 = time.time(); common.reset_scene(); objs, meta = fn({}, 1); ob = objs[0]; ob.name = name; ratios = meta.get("lod_ratios"); exp = [ob]; lods = []
    ob.name = name + "_LOD0"
    for i, r in enumerate(ratios[1:], 1): exp.append(common.decimate_copy(ob, r, f"{name}_LOD{i}"))
    lods = [len(o.data.polygons) for o in exp]; st = common.stats([ob]); path = os.path.join(args.out, f"{aid}_{name}.fbx"); common.export_fbx(path, exp)
    route = "A" if aid.startswith("A-31") else "B"
    json.dump({"id": aid, "name": name, "origin": "procedural", "generator": f"ArtSource/Scripts/g15bl/props_cmp.py (route {route})", "seed": 1, "params": {}, "stats": st, "lod_tris": lods, "meta": {"seconds": round(time.time() - t0, 3)}, "problems": [], "fbx": os.path.basename(path)},
              open(os.path.join(args.out, f"{aid}_{name}.json"), "w"), indent=2, sort_keys=True)
    print(f"OK {aid} {name} tris={lods} size={[round(x, 2) for x in st['size']]} {time.time()-t0:.2f}s")
