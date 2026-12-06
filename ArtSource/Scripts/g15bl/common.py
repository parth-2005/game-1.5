import bpy, bmesh, json, math, os, random, hashlib
from mathutils import Vector

PIVOT_NOTE = "Pivots: wall modules at bottom-left end (x along wall, thickness centred on y=0); props at bottom centre."

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0

def rng(seed, key):
    """Deterministic per-asset stream, independent of generation order."""
    return random.Random(hashlib.sha256(f"{seed}:{key}".encode()).hexdigest())

class Mesh:
    """bmesh builder with named material slots and metre-scaled UVs (1 UV unit = 1 m)."""
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.mats = []; self.keep_uv = set(); self.quad_uv = {}

    def mat_index(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        """Axis-aligned box, outward normals. Corners are sorted so callers can pass any order."""
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        if (x1 - x0) < 1e-6 or (y1 - y0) < 1e-6 or (z1 - z0) < 1e-6: return
        bm = self.bm; mi = self.mat_index(mat)
        v = [bm.verts.new(p) for p in ((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1))]
        for idx in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            f = bm.faces.new([v[i] for i in idx]); f.material_index = mi

    def prism_gable(self, x0, x1, y0, y1, z0, rise, mat, bottom_mat=None):
        """Gable roof prism, ridge along X, closed, outward normals. bottom_mat lets the underside read as a ceiling."""
        bm = self.bm; mi = self.mat_index(mat); bi = self.mat_index(bottom_mat or mat)
        ym = (y0 + y1) / 2
        a = [bm.verts.new(p) for p in ((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,ym,z0+rise),(x1,ym,z0+rise))]
        for idx, m in (((0,3,2,1), bi), ((0,1,5,4), mi), ((3,4,5,2), mi), ((0,4,3), mi), ((1,2,5), mi)):
            f = bm.faces.new([a[i] for i in idx]); f.material_index = m

    def obox(self, cx, cy, cz, sx, sy, sz, mat, rx=0.0, rz=0.0):
        """Oriented box: centre, full sizes, rotation about X (rx deg) then Z (rz deg). Proper rotation keeps outward winding."""
        from mathutils import Matrix
        bm = self.bm; mi = self.mat_index(mat); R = Matrix.Rotation(math.radians(rz), 3, 'Z') @ Matrix.Rotation(math.radians(rx), 3, 'X')
        v = [bm.verts.new(R @ Vector((x * sx / 2, y * sy / 2, z * sz / 2)) + Vector((cx, cy, cz))) for (x, y, z) in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
        for idx in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            f = bm.faces.new([v[i] for i in idx]); f.material_index = mi

    def quad_xz(self, x0, z0, x1, z1, y, mat):
        """Vertical quad facing -Y (outward) with explicit 0..1 UVs (kept by finish()). Used for decals such as grime streaks."""
        bm = self.bm; mi = self.mat_index(mat); self.keep_uv.add(mi)
        v = [bm.verts.new(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
        f = bm.faces.new(v); f.material_index = mi; self.quad_uv[f.index] = [(0, 0), (1, 0), (1, 1), (0, 1)] if False else None

    def cylinder(self, cx, cy, z0, z1, r, mat, seg=16):
        bm = self.bm; mi = self.mat_index(mat)
        lo = [bm.verts.new((cx + r*math.cos(2*math.pi*i/seg), cy + r*math.sin(2*math.pi*i/seg), z0)) for i in range(seg)]
        hi = [bm.verts.new((cx + r*math.cos(2*math.pi*i/seg), cy + r*math.sin(2*math.pi*i/seg), z1)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((lo[i], lo[j], hi[j], hi[i])); f.material_index = mi
        f = bm.faces.new(lo[::-1]); f.material_index = mi
        f = bm.faces.new(hi); f.material_index = mi

    def finish(self, uv_tile=1.0):
        """Recalc normals, world-scale box-projected UVs (UV = metres / uv_tile), build object."""
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uvl = bm.loops.layers.uv.verify()
        for f in bm.faces:
            if f.material_index in self.keep_uv:
                xs = sorted({round(l.vert.co.x, 5) for l in f.loops}); zs = sorted({round(l.vert.co.z, 5) for l in f.loops}); ys_ = sorted({round(l.vert.co.y, 5) for l in f.loops}); ax_h = xs if len(xs) > 1 else ys_
                for l in f.loops:
                    h = ax_h; u = 0.0 if abs(((l.vert.co.x if len(xs) > 1 else l.vert.co.y) - h[0])) < 1e-4 else 1.0; vv = 0.0 if abs(l.vert.co.z - zs[0]) < 1e-4 else 1.0; l[uvl].uv = (u, vv)
                continue
            n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                u, v = {0: (p.y, p.z), 1: (p.x, p.z), 2: (p.x, p.y)}[ax]
                l[uvl].uv = (u / uv_tile, v / uv_tile)
        me = bpy.data.meshes.new(self.name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob)
        for m in self.mats:
            mat = bpy.data.materials.get(m) or bpy.data.materials.new(m)
            me.materials.append(mat)
        for p in me.polygons: p.use_smooth = False
        return ob

def bevel(ob, width=0.01, segments=2):
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("bevel", 'BEVEL'); m.width = width; m.segments = segments; m.limit_method = 'ANGLE'
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    for p in ob.data.polygons: p.use_smooth = True
    # keep hard shading on flat faces via auto-smooth equivalent
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception: pass

def decimate_copy(ob, ratio, name):
    c = ob.copy(); c.data = ob.data.copy(); c.name = name; bpy.context.scene.collection.objects.link(c)
    bpy.context.view_layer.objects.active = c
    m = c.modifiers.new("dec", 'DECIMATE'); m.ratio = ratio
    bpy.ops.object.select_all(action='DESELECT'); c.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    return c

def stats(objs):
    tris = 0; bb_min = Vector((1e9,)*3); bb_max = Vector((-1e9,)*3); mats = set(); uv = True
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        me = ob.data; me.calc_loop_triangles(); tris += len(me.loop_triangles)
        uv = uv and len(me.uv_layers) > 0
        for m in me.materials: mats.add(m.name)
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            bb_min = Vector(map(min, bb_min, w)); bb_max = Vector(map(max, bb_max, w))
    return {"tris": tris, "bbox_min": list(bb_min), "bbox_max": list(bb_max), "size": list(bb_max - bb_min), "materials": sorted(mats), "has_uv": uv}

def export_fbx(path, objs):
    """Unity's FBX importer maps Blender (x,y,z) -> Unity (-x, z, -y). We bake a 180deg Z rotation into the mesh so the final
    mapping is Unity (x, z, y): Blender +X -> Unity +X, Blender +Y -> Unity +Z, exterior wall face (-Y) -> Unity -Z. (ADR-003)"""
    from mathutils import Matrix
    for o in objs: o.data.transform(Matrix.Rotation(math.pi, 4, 'Z')); o.data.update()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='Z', axis_up='Y',
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, mesh_smooth_type='FACE',
        add_leaf_bones=False, use_mesh_modifiers=True, embed_textures=False, path_mode='STRIP')
