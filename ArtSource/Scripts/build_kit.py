"""blender -b --python ArtSource/Scripts/build_kit.py -- --out Assets/Game15/Generated/Models --seed 1 [--only A-0001,...]
Builds catalog assets (+ LOD chains where declared), validates, exports FBX + JSON sidecar, writes kit_report.json. Exit 1 on failure."""
import sys, os, json, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from g15bl import common, kit, kit_in

def parse():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--only", default=""); ap.add_argument("--catalog", default="e1", help="e1 (E1.1 kit) or in (Indian-style kit v2)"); return ap.parse_args(a)

def main():
    a = parse(); only = set(filter(None, a.only.split(","))); report = {"seed": a.seed, "blender": bpy.app.version_string, "assets": {}}; fail = 0
    for aid, (name, fn, params) in (kit_in.CATALOG_IN if a.catalog == 'in' else kit.CATALOG).items():
        if only and aid not in only: continue
        t0 = time.time(); common.reset_scene()
        try:
            objs, meta = fn(dict(params), a.seed) if fn.__code__.co_argcount == 2 else fn(dict(params), a.seed, common.rng(a.seed, aid))
            main_ob = objs[0]; main_ob.name = name; st = common.stats([main_ob])
            problems = []
            if st["tris"] == 0: problems.append("no triangles")
            if not st["has_uv"]: problems.append("missing UVs")
            if any(not m.startswith("g15_") for m in st["materials"]): problems.append("unprefixed material")
            if any(s > 20 or s <= 0 for s in st["size"]): problems.append("implausible size")
            export = [main_ob]; lods = []
            ratios = meta.get("lod_ratios")
            if ratios:
                main_ob.name = name + "_LOD0"; export = [main_ob]
                for i, r in enumerate(ratios[1:], 1):
                    export.append(common.decimate_copy(main_ob, r, f"{name}_LOD{i}"))
                lods = [common.stats([o])["tris"] for o in export]
            path = os.path.join(a.out, f"{aid}_{name}.fbx")
            common.export_fbx(path, export)
            side = {"id": aid, "name": name, "origin": "procedural", "generator": "ArtSource/Scripts/g15bl/kit.py", "seed": a.seed,
                    "params": params, "stats": st, "lod_tris": lods, "meta": meta, "problems": problems, "fbx": os.path.basename(path)}
            json.dump(side, open(os.path.join(a.out, f"{aid}_{name}.json"), "w"), indent=2, sort_keys=True)
            side["seconds"] = round(time.time() - t0, 3); report["assets"][aid] = side
            if problems: fail += 1; print("FAIL", aid, problems)
            else: print("OK", aid, name, st["tris"], "tris", side["seconds"], "s")
        except Exception as e:
            import traceback; traceback.print_exc(); fail += 1; report["assets"][aid] = {"error": str(e)}
    json.dump(report, open(os.path.join(a.out, "kit_report.json" if a.catalog == "e1" else "kit_report_in.json"), "w"), indent=2, sort_keys=True)
    sys.exit(1 if fail else 0)

main()
