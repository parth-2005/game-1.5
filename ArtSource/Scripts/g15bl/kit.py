"""Procedural asset builders. Each returns (objects, extra_meta). Dimensions in metres.
Conventions: exterior face of walls is -Y; wall pivot at bottom-left end (x along wall), thickness centred on y=0;
floor slab top at z=0; props pivot at bottom centre; door leaf pivot at hinge edge."""
import math
from .common import Mesh, bevel, decimate_copy

T = 0.2      # wall thickness
H = 2.8      # wall height above slab top
L = 2.0      # module width
STOREY = 3.0 # slab 0.2 + wall 2.8

BRICK, PLASTER, TRIM, GLASS = "g15_brick", "g15_plaster", "g15_trim_white", "g15_glass"
WOOD_D, WOOD_L, WOOD_FLOOR, ROOF, FABRIC, METAL, CONCRETE = "g15_wood_dark", "g15_wood_light", "g15_wood_floor", "g15_roof_tile", "g15_fabric", "g15_metal", "g15_concrete"

def _wall(m, ox=None, oz=None):
    """Two-skin wall (brick outside=-Y, plaster inside=+Y) with an optional rectangular opening."""
    for (y0, y1, mat) in ((-T/2, 0, BRICK), (0, T/2, PLASTER)):
        if ox is None:
            m.box(0, y0, 0, L, y1, H, mat); continue
        (x0, x1), (z0, z1) = ox, oz
        m.box(0, y0, 0, x0, y1, H, mat); m.box(x1, y0, 0, L, y1, H, mat)
        m.box(x0, y0, 0, x1, y1, z0, mat) if z0 > 0 else None
        m.box(x0, y0, z1, x1, y1, H, mat)
    m.box(0, T/2, 0, L, T/2 + 0.015, 0.12, TRIM)  # interior baseboard (skipped across door in door module)

def wall_solid(p, seed):
    m = Mesh("wall_solid_2m"); _wall(m); return [m.finish(1.0)], {}

def wall_door(p, seed):
    w = p.get("opening_w", 1.1); h = p.get("opening_h", 2.1)
    x0 = (L - w) / 2; m = Mesh("wall_door_2m")
    for (y0, y1, mat) in ((-T/2, 0, BRICK), (0, T/2, PLASTER)):
        m.box(0, y0, 0, x0, y1, H, mat); m.box(x0 + w, y0, 0, L, y1, H, mat); m.box(x0, y0, h, x0 + w, y1, H, mat)
    m.box(0, T/2, 0, x0, T/2 + 0.015, 0.12, TRIM); m.box(x0 + w, T/2, 0, L, T/2 + 0.015, 0.12, TRIM)
    f = 0.05  # frame
    m.box(x0, -T/2 - 0.01, 0, x0 + f, T/2 + 0.01, h, TRIM); m.box(x0 + w - f, -T/2 - 0.01, 0, x0 + w, T/2 + 0.01, h, TRIM)
    m.box(x0, -T/2 - 0.01, h - f, x0 + w, T/2 + 0.01, h, TRIM)
    return [m.finish(1.0)], {"opening": {"x0": x0, "x1": x0 + w, "height": h}}

def wall_window(p, seed):
    ow = p.get("opening_w", 1.2); oh = p.get("opening_h", 1.2); sill = p.get("sill", 0.9)
    x0 = (L - ow) / 2; x1 = x0 + ow; z0 = sill; z1 = sill + oh
    m = Mesh(p.get("name", "wall_window_2m")); _wall(m, (x0, x1), (z0, z1))
    f = 0.05
    m.box(x0, -T/2 - 0.01, z0, x1, T/2 + 0.01, z0 + f, TRIM); m.box(x0, -T/2 - 0.01, z1 - f, x1, T/2 + 0.01, z1, TRIM)
    m.box(x0, -T/2 - 0.01, z0, x0 + f, T/2 + 0.01, z1, TRIM); m.box(x1 - f, -T/2 - 0.01, z0, x1, T/2 + 0.01, z1, TRIM)
    mid = (x0 + x1) / 2; m.box(mid - 0.02, -0.02, z0, mid + 0.02, 0.02, z1, TRIM)   # mullion
    m.box(x0 + f, -0.005, z0 + f, x1 - f, 0.005, z1 - f, GLASS)
    m.box(x0 - 0.04, -T/2 - 0.06, z0 - 0.03, x1 + 0.04, T/2 - 0.0, z0, CONCRETE)    # exterior sill
    return [m.finish(1.0)], {"opening": {"x0": x0, "x1": x1, "z0": z0, "z1": z1}}

def wall_corner(p, seed):
    m = Mesh("wall_corner_post"); m.box(-T/2, -T/2, 0, T/2, T/2, H, BRICK); return [m.finish(1.0)], {}

def floor_slab(p, seed):
    m = Mesh("floor_slab_2m"); m.box(0, 0, -0.001, L, L, 0.0, WOOD_FLOOR)  # finish layer on top
    m.box(0, 0, -0.2, L, L, -0.001, PLASTER)  # underside reads as a plastered ceiling
    return [m.finish(1.0)], {}

def roof_gable(p, seed):
    span = p.get("span", 8.0); rise = p.get("rise", 2.4); oh = 0.35
    m = Mesh("roof_gable_2x8"); m.prism_gable(0, L, -oh, span + oh, 0, rise, ROOF, PLASTER)
    return [m.finish(1.0)], {}

def stairs(p, seed):
    n = p.get("steps", 15); rise = STOREY / n; tread = p.get("tread", 0.23); w = p.get("width", 1.8)
    m = Mesh("stairs_straight_3m")
    for i in range(n): m.box(0, i * tread, 0, w, (i + 1) * tread, (i + 1) * rise, WOOD_L)
    return [m.finish(1.0)], {"steps": n, "riser": rise, "tread": tread, "run": n * tread}

def wall_interior(p, seed):
    """Interior partition: plaster both sides, optional door opening. Faces +Y and -Y are both interior."""
    door = p.get("door", False); w = 1.1; h = 2.1; x0 = (L - w) / 2
    m = Mesh("wall_interior_door_2m" if door else "wall_interior_solid_2m")
    for (y0, y1) in ((-T/2, 0), (0, T/2)):
        if not door: m.box(0, y0, 0, L, y1, H, PLASTER)
        else: m.box(0, y0, 0, x0, y1, H, PLASTER); m.box(x0 + w, y0, 0, L, y1, H, PLASTER); m.box(x0, y0, h, x0 + w, y1, H, PLASTER)
    for sgn, y in ((1, T/2), (-1, -T/2)):
        ya, yb = (y, y + 0.015 * sgn)
        if not door: m.box(0, ya, 0, L, yb, 0.12, TRIM)
        else: m.box(0, ya, 0, x0, yb, 0.12, TRIM); m.box(x0 + w, ya, 0, L, yb, 0.12, TRIM)
    if door:
        f = 0.05
        m.box(x0, -T/2 - 0.01, 0, x0 + f, T/2 + 0.01, h, TRIM); m.box(x0 + w - f, -T/2 - 0.01, 0, x0 + w, T/2 + 0.01, h, TRIM)
        m.box(x0, -T/2 - 0.01, h - f, x0 + w, T/2 + 0.01, h, TRIM)
    return [m.finish(1.0)], ({"opening": {"x0": x0, "x1": x0 + w, "height": h}} if door else {})

def wall_interior_door(p, seed): return wall_interior({"door": True}, seed)

def band_brick(p, seed):
    """Perimeter infill that closes the 0.2 m slab gap between storeys on the exterior (brick outside, plaster inside)."""
    m = Mesh("band_brick_2m"); m.box(0, -T/2, 0, L, 0, 0.2, BRICK); m.box(0, 0, 0, L, T/2, 0.2, PLASTER); return [m.finish(1.0)], {}

def railing(p, seed):
    m = Mesh("railing_2m")
    for i in range(5): m.box(i * 0.5 - 0.02 if i < 4 else L - 0.04, -0.02, 0, i * 0.5 + 0.02 if i < 4 else L, 0.02, 0.95, WOOD_D)
    m.box(0, -0.04, 0.92, L, 0.04, 0.98, WOOD_D)
    return [m.finish(1.0)], {}

def door_leaf(p, seed):
    m = Mesh("door_leaf"); m.box(0, -0.02, 0, 1.0, 0.02, 2.05, WOOD_D)
    m.box(0.88, 0.02, 0.98, 0.96, 0.06, 1.02, METAL); m.box(0.88, -0.06, 0.98, 0.96, -0.02, 1.02, METAL)
    ob = m.finish(1.0); return [ob], {"hinge": "x=0 edge, rotate about Y(up)"}

# ---- furniture ----
def chair(p, seed, rng=None):
    """Parametric dining chair (hero asset for LOD + variation tests)."""
    r = rng
    w = p.get("w", 0.45); seat_h = p.get("seat_h", 0.46); back_h = p.get("back_h", 0.45); slats = p.get("slats", 3)
    wood = p.get("wood", WOOD_L); leg = 0.04
    m = Mesh(p.get("name", "chair_dining"))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box(sx * (w/2 - leg/2) - leg/2, sy * (w/2 - leg/2) - leg/2, 0, sx * (w/2 - leg/2) + leg/2, sy * (w/2 - leg/2) + leg/2, seat_h, wood)
    m.box(-w/2, -w/2, seat_h, w/2, w/2, seat_h + 0.04, wood)
    m.box(-w/2 + 0.01, -w/2 + 0.01, seat_h + 0.04, w/2 - 0.01, w/2 - 0.01, seat_h + 0.08, FABRIC)  # cushion
    by = w/2 - leg
    for sx in (-1, 1): m.box(sx * (w/2 - leg/2) - leg/2, by - leg/2, seat_h + 0.04, sx * (w/2 - leg/2) + leg/2, by + leg/2, seat_h + 0.04 + back_h, wood)
    top = seat_h + 0.04 + back_h
    gap = back_h / (slats + 1)
    for i in range(slats):
        z = seat_h + 0.08 + gap * (i + 0.5) + (i * 0.0)
        m.box(-w/2 + leg, by - 0.01, z, w/2 - leg, by + 0.01, z + 0.05, wood)
    m.box(-w/2, by - 0.02, top - 0.04, w/2, by + 0.02, top, wood)
    ob = m.finish(1.0); bevel(ob, 0.006, 2); return [ob], {"lod_ratios": [1.0, 0.5, 0.2]}

def table(p, seed, rng=None):
    w, d, h = p.get("w", 1.6), p.get("d", 0.9), p.get("h", 0.76); m = Mesh("table_dining"); leg = 0.07
    m.box(-w/2, -d/2, h - 0.04, w/2, d/2, h, WOOD_L)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(sx * (w/2 - 0.08) - leg/2, sy * (d/2 - 0.08) - leg/2, 0, sx * (w/2 - 0.08) + leg/2, sy * (d/2 - 0.08) + leg/2, h - 0.04, WOOD_D)
    ob = m.finish(1.0); bevel(ob, 0.005, 2); return [ob], {}

def bed(p, seed, rng=None):
    w, l = 1.6, 2.0; m = Mesh("bed_double")
    m.box(-w/2, -l/2, 0.15, w/2, l/2, 0.35, WOOD_D); m.box(-w/2 + 0.04, -l/2 + 0.04, 0.35, w/2 - 0.04, l/2 - 0.04, 0.55, FABRIC)
    m.box(-w/2, l/2 - 0.06, 0.0, w/2, l/2, 1.1, WOOD_D)
    for sx in (-1, 1): m.box(sx * 0.35 - 0.3, l/2 - 0.5, 0.55, sx * 0.35 + 0.3, l/2 - 0.1, 0.68, FABRIC)
    ob = m.finish(1.0); bevel(ob, 0.01, 2); return [ob], {}

def sofa(p, seed, rng=None):
    w, d = 2.1, 0.9; m = Mesh("sofa_3seat")
    m.box(-w/2, -d/2, 0.1, w/2, d/2, 0.4, FABRIC); m.box(-w/2, d/2 - 0.2, 0.4, w/2, d/2, 0.85, FABRIC)
    for sx in (-1, 1): m.box(sx * (w/2 - 0.1) - 0.1, -d/2, 0.4, sx * (w/2 - 0.1) + 0.1, d/2 - 0.2, 0.62, FABRIC)
    for i in range(3): m.box(-w/2 + 0.2 + i * 0.57, -d/2 + 0.05, 0.4, -w/2 + 0.2 + (i + 1) * 0.57 - 0.02, d/2 - 0.22, 0.52, FABRIC)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(sx * (w/2 - 0.1) - 0.025, sy * (d/2 - 0.1) - 0.025, 0, sx * (w/2 - 0.1) + 0.025, sy * (d/2 - 0.1) + 0.025, 0.1, WOOD_D)
    ob = m.finish(1.0); bevel(ob, 0.04, 3); return [ob], {}

def bookcase(p, seed, rng=None):
    w, d, h, shelves = 0.9, 0.3, 1.9, p.get("shelves", 5); m = Mesh("bookcase")
    m.box(-w/2, -d/2, 0, -w/2 + 0.025, d/2, h, WOOD_D); m.box(w/2 - 0.025, -d/2, 0, w/2, d/2, h, WOOD_D)
    m.box(-w/2, d/2 - 0.01, 0, w/2, d/2, h, WOOD_D)
    for i in range(shelves + 1): z = i * (h - 0.025) / shelves; m.box(-w/2, -d/2, z, w/2, d/2, z + 0.025, WOOD_D)
    ob = m.finish(1.0); return [ob], {}

def counter(p, seed, rng=None):
    w, d, h = 2.4, 0.6, 0.9; m = Mesh("counter_kitchen")
    m.box(-w/2, -d/2, 0.1, w/2, d/2, h - 0.04, WOOD_L); m.box(-w/2 - 0.01, -d/2 - 0.02, h - 0.04, w/2 + 0.01, d/2 + 0.02, h, CONCRETE)
    m.box(-w/2, -d/2, 0, w/2, d/2 - 0.05, 0.1, WOOD_D)
    for i in range(1, 4): m.box(-w/2 + i * w/4 - 0.005, -d/2 - 0.01, 0.1, -w/2 + i * w/4 + 0.005, -d/2, h - 0.04, WOOD_D)
    ob = m.finish(1.0); return [ob], {}

def wardrobe(p, seed, rng=None):
    w, d, h = 1.2, 0.6, 2.1; m = Mesh("wardrobe")
    m.box(-w/2, -d/2, 0, w/2, d/2, h, WOOD_L); m.box(-0.005, -d/2 - 0.01, 0.05, 0.005, -d/2, h - 0.05, WOOD_D)
    m.box(-0.08, -d/2 - 0.03, 1.0, -0.06, -d/2, 1.2, METAL); m.box(0.06, -d/2 - 0.03, 1.0, 0.08, -d/2, 1.2, METAL)
    ob = m.finish(1.0); return [ob], {}

def lamp_floor(p, seed, rng=None):
    m = Mesh(p.get("name", "lamp_floor")); h = p.get("h", 1.55); sh = p.get("shade_r", 0.18)
    m.cylinder(0, 0, 0, 0.03, 0.15, METAL, 24); m.cylinder(0, 0, 0.03, h - 0.3, 0.015, METAL, 12)
    m.cylinder(0, 0, h - 0.3, h, sh, FABRIC, 24)
    ob = m.finish(1.0); return [ob], {"lod_ratios": [1.0, 0.5, 0.25]}

def orientation_probe(p, seed):
    """Asymmetric marker to verify Blender->FBX->Unity axes, handedness and scale. Sizes: X=1, Y=2, Z=3 m."""
    m = Mesh("orientation_probe"); m.box(0, 0, 0, 1, 2, 3, PLASTER); m.box(1, 0, 0, 1.5, 0.5, 0.5, METAL)
    return [m.finish(1.0)], {}

# Stable ID catalog: ID -> (builder, params, expected size tolerance box or None, tags)
CATALOG = {
    "A-0001": ("wall_solid_2m", wall_solid, {}),
    "A-0002": ("wall_door_2m", wall_door, {}),
    "A-0003": ("wall_window_2m", wall_window, {}),
    "A-0004": ("wall_corner_post", wall_corner, {}),
    "A-0005": ("floor_slab_2m", floor_slab, {}),
    "A-0006": ("roof_gable_2x8", roof_gable, {}),
    "A-0007": ("stairs_straight_3m", stairs, {}),
    "A-0008": ("door_leaf", door_leaf, {}),
    "A-0009": ("wall_interior_solid_2m", wall_interior, {}),
    "A-0010": ("wall_interior_door_2m", wall_interior_door, {}),
    "A-0011": ("railing_2m", railing, {}),
    "A-0012": ("band_brick_2m", band_brick, {}),
    "A-0101": ("bed_double", bed, {}),
    "A-0102": ("table_dining", table, {}),
    "A-0103": ("chair_dining", chair, {}),
    "A-0104": ("sofa_3seat", sofa, {}),
    "A-0105": ("bookcase", bookcase, {}),
    "A-0106": ("counter_kitchen", counter, {}),
    "A-0107": ("wardrobe", wardrobe, {}),
    "A-0108": ("lamp_floor", lamp_floor, {}),
    "A-0900": ("orientation_probe", orientation_probe, {}),
}
