"""Route A (procedural primitives, kit style) and Route B (detailed Blender modelling: profile revolve, bevel, subdivision, lofted blades) builders for the four-way comparison pool.
Assets: P01 oil drum (simple, 0.9 m), P04 plastic chair (medium, 0.82 m), P11 ceiling fan (complex, 0.45 m). Builder space, Z up, pivot bottom-centre."""
import math, bmesh, bpy
from mathutils import Vector, Matrix
from .common import Mesh, bevel
STEEL, WHITE, BLACK, METAL = "g15_in_steel_blue", "g15_in_plastic_white", "g15_in_plastic_black", "g15_metal"

def _revolve(m, profile, mat, seg=48):
    """Revolve [(r,z),...] around Z into the Mesh bmesh (closed profile ends optional)."""
    bm = m.bm; mi = m.mat_index(mat); rings = []
    for (r, z) in profile: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg; f = bm.faces.new((rings[a][i], rings[a][j], rings[a + 1][j], rings[a + 1][i])); f.material_index = mi
    return rings

# ---------------- P01 oil drum ----------------
def drum_a(p, s):
    m = Mesh("oil_drum_a"); m.cylinder(0, 0, 0, 0.88, 0.29, STEEL, 24)
    for z in (0.06, 0.44, 0.80): m.cylinder(0, 0, z, z + 0.035, 0.3, STEEL, 24)
    return [m.finish(1.0)], {"lod_ratios": [1.0, 0.5, 0.25]}
def drum_b(p, s):
    m = Mesh("oil_drum_b"); R = 0.29; prof = [(0.0, 0.0), (R - 0.03, 0.0), (R, 0.015), (R + 0.012, 0.05), (R, 0.085)]
    for z0 in (0.2, 0.44, 0.68):   # swaged ribs
        prof += [(R - 0.006, z0), (R + 0.012, z0 + 0.03), (R - 0.006, z0 + 0.06)]
    prof += [(R, 0.80), (R + 0.012, 0.835), (R, 0.87), (R - 0.03, 0.88), (R - 0.06, 0.865), (0.1, 0.865), (0.1, 0.85), (0.0, 0.85)]
    _revolve(m, prof, STEEL, 64); m.cylinder(0.16, 0.0, 0.85, 0.87, 0.035, METAL, 16); m.cylinder(-0.14, 0.08, 0.85, 0.866, 0.025, METAL, 12)   # bungs
    ob = m.finish(1.0); bevel(ob, 0.003, 1); return [ob], {"lod_ratios": [1.0, 0.5, 0.2]}

# ---------------- P04 plastic chair ----------------
def chair_a(p, s):
    m = Mesh("plastic_chair_a"); m.box(-0.23, -0.21, 0.43, 0.23, 0.21, 0.47, WHITE)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(sx * 0.2 - 0.015, sy * 0.18 - 0.015, 0, sx * 0.2 + 0.015, sy * 0.18 + 0.015, 0.43, WHITE)
    m.obox(0, 0.22, 0.66, 0.44, 0.04, 0.38, WHITE, rx=-12); return [m.finish(1.0)], {"lod_ratios": [1.0, 0.5, 0.25]}
def chair_b(p, s):
    m = Mesh("plastic_chair_b")
    bm = m.bm; mi = m.mat_index(WHITE)
    def shell(sx, sy, z, th, rx=0.0, rz=0.0): m.obox(0, 0, z, sx, sy, th, WHITE, rx=rx, rz=rz)
    shell(0.46, 0.44, 0.45, 0.045)                                                      # seat shell
    for sx in (-1, 1): m.obox(sx * 0.215, 0.205, 0.67, 0.035, 0.05, 0.40, WHITE, rx=-12)  # backrest side rails
    m.obox(0, 0.225, 0.78, 0.46, 0.04, 0.09, WHITE, rx=-12); m.obox(0, 0.225, 0.62, 0.40, 0.03, 0.12, WHITE, rx=-12)   # top rail + back panel
    for sx in (-1, 1):
        for sy in (-1, 1): m.obox(sx * 0.205, sy * 0.185, 0.215, 0.032, 0.032, 0.43, METAL, rx=sy * 3, rz=0)   # splayed tube legs
    m.box(-0.21, -0.19, 0.12, 0.21, -0.17, 0.14, METAL); m.box(-0.21, 0.17, 0.12, 0.21, 0.19, 0.14, METAL)   # stretchers
    ob = m.finish(1.0); mod = ob.modifiers.new("sub", 'SUBSURF'); mod.levels = 1; bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=mod.name); bevel(ob, 0.004, 2)
    return [ob], {"lod_ratios": [1.0, 0.5, 0.2]}

# ---------------- P11 ceiling fan ----------------
def fan_a(p, s):
    m = Mesh("ceiling_fan_a"); m.cylinder(0, 0, 0.0, 0.1, 0.1, METAL, 16); m.cylinder(0, 0, 0.1, 0.4, 0.012, METAL, 8); m.cylinder(0, 0, 0.4, 0.45, 0.07, METAL, 16)
    for k in range(3): m.obox(math.cos(math.radians(k * 120)) * 0.32, math.sin(math.radians(k * 120)) * 0.32, 0.05, 0.55, 0.14, 0.012, g15_teak(), rz=k * 120)
    return [m.finish(1.0)], {"lod_ratios": [1.0, 0.5, 0.25]}
def g15_teak(): return "g15_in_teak"
def fan_b(p, s):
    m = Mesh("ceiling_fan_b"); prof = [(0.0, 0.0), (0.09, 0.0), (0.115, 0.02), (0.12, 0.06), (0.105, 0.085), (0.06, 0.1), (0.04, 0.11)]; _revolve(m, prof, METAL, 40)
    m.cylinder(0, 0, 0.1, 0.38, 0.011, METAL, 10); _revolve(m, [(0.05, 0.38), (0.07, 0.395), (0.06, 0.42), (0.035, 0.44), (0.0, 0.44)], METAL, 24)
    n = 5
    for k in range(n):   # airfoil-ish blades: arm + paddle with pitch and slight droop, lofted from 6 stations
        a0 = k * 360 / n
        for i in range(6):
            t0, t1 = i / 6, (i + 1) / 6; r0, r1 = 0.14 + t0 * 0.44, 0.14 + t1 * 0.44; w = 0.10 + 0.05 * math.sin(math.pi * (t0 + 0.1)); pitch = 12 + 6 * t0; droop = 0.02 * t0
            m.obox(math.cos(math.radians(a0)) * (r0 + r1) / 2, math.sin(math.radians(a0)) * (r0 + r1) / 2, 0.055 - droop, (r1 - r0) * 1.04, w, 0.010, g15_teak(), rx=pitch, rz=a0)
        m.box(-0.012, -0.012, 0.0, 0.012, 0.012, 0.03, METAL)
    ob = m.finish(1.0); bevel(ob, 0.002, 1); return [ob], {"lod_ratios": [1.0, 0.5, 0.2]}

CMP = {  # id -> (name, builder, expected size note)
    "A-3101": ("oil_drum_A", drum_a), "A-3102": ("plastic_chair_A", chair_a), "A-3103": ("ceiling_fan_A", fan_a),
    "A-3201": ("oil_drum_B", drum_b), "A-3202": ("plastic_chair_B", chair_b), "A-3203": ("ceiling_fan_B", fan_b),
}
