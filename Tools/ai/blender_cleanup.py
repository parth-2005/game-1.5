"""AI mesh -> Unity-ready asset cleanup (E1.2 WS3). blender -b --python Tools/ai/blender_cleanup.py -- --in X.glb --id A-3001 --name oil_drum_ai --height 0.9 --tris 2500 --aspect 1.4 --out DIR [--prompt ..]
Steps (each timed): orient (automatic, from the source image aspect + base footprint) -> remove loose parts -> weld/normals -> scale+pivot -> decimate -> smart-UV -> bake vertex colours to a 1024 albedo -> LODs -> ADR-003 export + sidecar.
Collision hulls (CoACD) are computed separately by Tools/ai/coacd_boxes.py from the LOD0 mesh. Everything is logged so human/agent intervention and failures can be counted."""
import bpy, bmesh, sys, os, json, time, math, argparse
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser(); ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--id", required=True); ap.add_argument("--name", required=True); ap.add_argument("--height", type=float, required=True)
ap.add_argument("--tris", type=int, default=3000); ap.add_argument("--aspect", type=float, default=1.0, help="height / max(width,depth) from the source image silhouette"); ap.add_argument("--out", required=True)
ap.add_argument("--prompt", default=""); ap.add_argument("--model", default="TripoSR"); ap.add_argument("--seed", default=""); ap.add_argument("--res", type=int, default=1024)
args = ap.parse_args(a); T = {}; t_all = time.time()
def timed(name):
    class C:
        def __enter__(s): s.t = time.time()
        def __exit__(s, *e): T[name] = round(time.time() - s.t, 2)
    return C()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=args.inp)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; ob.name = args.name
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = ob.data; raw_tris = len(me.polygons)
def verts_np(o): return [(o.matrix_world @ v.co) for v in o.data.vertices]
# ---- 1. orientation (6 candidate up-axes scored on aspect error and base footprint) ----
with timed("orient"):
    V = [v.co.copy() for v in me.vertices]; best = None
    for axis, sign, rot in ((2, 1, Matrix.Identity(3)), (2, -1, Matrix.Rotation(math.pi, 3, 'X')), (1, 1, Matrix.Rotation(math.radians(90), 3, 'X')), (1, -1, Matrix.Rotation(math.radians(-90), 3, 'X')),
                            (0, 1, Matrix.Rotation(math.radians(-90), 3, 'Y')), (0, -1, Matrix.Rotation(math.radians(90), 3, 'Y'))):
        W = [rot @ v for v in V]; zs = [w.z for w in W]; zmin, zmax = min(zs), max(zs); h = zmax - zmin or 1e-6
        wx = max(w.x for w in W) - min(w.x for w in W); wy = max(w.y for w in W) - min(w.y for w in W); asp = h / max(wx, wy, 1e-6)
        low = [w for w in W if w.z < zmin + 0.05 * h]; high = [w for w in W if w.z > zmax - 0.05 * h]; base = (len(low) - len(high)) / max(len(W), 1)
        score = abs(math.log(max(asp, 1e-3) / max(args.aspect, 1e-3))) - 2.0 * base
        if best is None or score < best[0]: best = (score, rot, asp, sign, axis)
    me.transform(best[1].to_4x4()); me.update(); T["orient_aspect_error"] = round(abs(math.log(best[2] / args.aspect)), 3)
# ---- 2. loose parts / weld / normals ----
with timed("cleanup"):
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    seen = set(); comps = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; comp = []; seen.add(f.index)
        while stack:
            c = stack.pop(); comp.append(c)
            for e in c.edges:
                for n in e.link_faces:
                    if n.index not in seen: seen.add(n.index); stack.append(n)
        comps.append(comp)
    comps.sort(key=len, reverse=True); keep = comps[0] if comps else []; drop = [f for c in comps[1:] if len(c) < 0.05 * len(keep) for f in c]
    bmesh.ops.delete(bm, geom=drop, context='FACES'); loose = len(comps) - 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); T["loose_parts_removed"] = len(drop) and loose
# ---- 3. scale + pivot (bottom centre) ----
with timed("scale_pivot"):
    zs = [v.co.z for v in me.vertices]; h = max(zs) - min(zs); s = args.height / h; me.transform(Matrix.Scale(s, 4))
    mn = Vector((min(v.co.x for v in me.vertices), min(v.co.y for v in me.vertices), min(v.co.z for v in me.vertices))); mx = Vector((max(v.co.x for v in me.vertices), max(v.co.y for v in me.vertices), max(v.co.z for v in me.vertices)))
    me.transform(Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))); me.update()
high = ob.copy(); high.data = me.copy(); high.name = args.name + "_high"; bpy.context.scene.collection.objects.link(high)
# ---- 4. decimate to budget ----
with timed("decimate"):
    ratio = min(1.0, args.tris / max(len(me.polygons), 1)); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    mod = ob.modifiers.new("dec", 'DECIMATE'); mod.ratio = ratio; bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in ob.data.polygons: p.use_smooth = True
# ---- 5. UV ----
with timed("uv"):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01); bpy.ops.object.mode_set(mode='OBJECT')
# ---- 6. bake vertex colours -> albedo ----
with timed("bake"):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 8
    img = bpy.data.images.new(f"g15_ai_{args.id}_albedo", args.res, args.res); mat_lo = bpy.data.materials.new(f"g15_ai_{args.id}"); mat_lo.use_nodes = True; nt = mat_lo.node_tree; tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; nt.nodes.active = tex
    ob.data.materials.clear(); ob.data.materials.append(mat_lo)
    mat_hi = bpy.data.materials.new("hi"); mat_hi.use_nodes = True; nh = mat_hi.node_tree; nh.nodes.clear(); ca = nh.nodes.new('ShaderNodeVertexColor'); em = nh.nodes.new('ShaderNodeEmission'); out = nh.nodes.new('ShaderNodeOutputMaterial')
    ca.layer_name = high.data.color_attributes[0].name if high.data.color_attributes else ""; nh.links.new(ca.outputs[0], em.inputs[0]); nh.links.new(em.outputs[0], out.inputs[0]); high.data.materials.clear(); high.data.materials.append(mat_hi)
    bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=0.03 * args.height, max_ray_distance=0.1 * args.height, margin=6)
    img.filepath_raw = os.path.join(args.out, f"g15_ai_{args.id}_albedo.png"); img.file_format = 'PNG'; os.makedirs(args.out, exist_ok=True); img.save()
    for n in list(mat_lo.node_tree.nodes):
        if n.type == 'BSDF_PRINCIPLED': mat_lo.node_tree.nodes.remove(n)
bpy.data.objects.remove(high, do_unlink=True)
# ---- 7. LODs + export ----
with timed("lods_export"):
    from mathutils import Matrix as M
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ArtSource", "Scripts")); from g15bl import common
    ob.name = args.name + "_LOD0"; exp = [ob]; tris = [len(ob.data.polygons) * 1]
    for i, r in enumerate((0.5, 0.2), 1): exp.append(common.decimate_copy(ob, r, f"{args.name}_LOD{i}")); tris.append(len(exp[-1].data.polygons))
    st = common.stats([ob]); path = os.path.join(args.out, f"{args.id}_{args.name}.fbx")
    for o in exp: o.data.materials.clear(); o.data.materials.append(mat_lo)
    common.export_fbx(path, exp)
try:   # LOD0 as OBJ (builder axes) for CoACD collision decomposition
    bpy.ops.object.select_all(action='DESELECT'); exp[0].select_set(True); bpy.context.view_layer.objects.active = exp[0]
    bpy.ops.wm.obj_export(filepath=path.replace(".fbx", "_lod0.obj"), export_selected_objects=True, forward_axis='Y', up_axis='Z', export_materials=False)
except Exception as _e: print("obj export failed", _e)
side = {"id": args.id, "name": args.name, "origin": "ai-generated", "generator": f"{args.model} -> Tools/ai/blender_cleanup.py", "seed": args.seed, "params": {"prompt": args.prompt, "target_height_m": args.height, "target_tris": args.tris, "aspect": args.aspect},
        "stats": st, "lod_tris": tris, "meta": {"raw_tris": raw_tris, "timings_s": T, "albedo": f"g15_ai_{args.id}_albedo.png", "material": f"g15_ai_{args.id}"}, "problems": [], "fbx": os.path.basename(path)}
T["total"] = round(time.time() - t_all, 2); json.dump(side, open(os.path.join(args.out, f"{args.id}_{args.name}.json"), "w"), indent=2, sort_keys=True)
print(f"OK {args.id} {args.name} raw={raw_tris} -> {tris} tris, size={[round(x,2) for x in st['size']]} m, total {T['total']} s, steps {T}")
