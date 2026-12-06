"""Indian-style (contemporary western-Indian coastal urban) architecture kit v2. Same conventions as kit.py (metres, exterior face -Y, module along +X, pivot bottom-left, thickness centred on y=0,
2 m grid) and the SAME functional openings as E1.1 (door 1.1 x 2.1 m, window 1.2 x 1.2 m at sill 0.9 m) so interiors, doors and traversal guarantees carry over.
Builders take params p: plaster (colour-wash material), accent, steel. Palette is applied per building when shells are merged in Blender."""
import math
from .common import Mesh, bevel
T, H, L = 0.2, 2.8, 2.0
INT = "g15_plaster"; PLINTH = "g15_in_cement_weathered"; RCC = "g15_in_rcc"; TEAK = "g15_in_teak"; GLASS = "g15_glass"; GRANITE = "g15_in_granite"; CORR = "g15_in_corrugated"
TILE = "g15_roof_tile"; BLACK = "g15_in_plastic_black"; TILEF = "g15_in_tile_floor"

def _pal(p): return p.get("plaster", "g15_in_plaster_white"), p.get("accent", "g15_in_plaster_ochre"), p.get("steel", "g15_in_steel_painted")

def _skin(m, p, openings=(), plinth=True, cornice=True, y_out=-T / 2):
    """Two-skin wall: exterior washed plaster + plinth band + RCC cornice; interior plaster + skirting. openings = [(x0,x1,z0,z1)] (z0=0 for doors)."""
    PW, ACC, _ = _pal(p); xs = [0.0]; segs = []
    for (x0, x1, z0, z1) in sorted(openings): segs.append((xs[-1], x0)); xs.append(x1)
    segs.append((xs[-1], L))
    for (y0, y1, mat) in ((y_out, 0, PW), (0, T / 2, INT)):
        for (a, b) in segs: m.box(a, y0, 0, b, y1, H, mat)
        for (x0, x1, z0, z1) in sorted(openings):
            if z0 > 0: m.box(x0, y0, 0, x1, y1, z0, mat)
            m.box(x0, y0, z1, x1, y1, H, mat)
    if plinth:
        for (a, b) in segs: m.box(a, y_out - 0.02, 0, b, y_out, 0.45, PLINTH)
        for (x0, x1, z0, z1) in sorted(openings):
            if z0 > 0: m.box(x0, y_out - 0.02, 0, x1, y_out, 0.45, PLINTH)
    if cornice: m.box(0, y_out - 0.05, H - 0.14, L, y_out, H, RCC); m.box(0, y_out - 0.07, H - 0.04, L, y_out, H, RCC)   # cornice with drip lip
    for (a, b) in segs: m.box(a, T / 2, 0, b, T / 2 + 0.015, 0.12, "g15_trim_white")                                       # interior skirting
def _chajja(m, xc, w, z, proj=0.55, y_out=-T / 2):
    m.box(xc - w / 2, y_out - proj, z, xc + w / 2, y_out, z + 0.07, RCC); m.box(xc - w / 2, y_out - proj, z + 0.07, xc + w / 2, y_out - proj + 0.04, z + 0.12, RCC)   # slab + upstand lip

def wall_in_solid(p, seed):
    m = Mesh("wall_in_solid_2m"); _skin(m, p); return [m.finish(1.0)], {}

def wall_in_door(p, seed):
    w, h = 1.1, 2.1; x0 = (L - w) / 2; m = Mesh("wall_in_door_2m"); _skin(m, p, [(x0, x0 + w, 0, h)])
    f = 0.08
    m.box(x0 - 0.0, -T / 2 - 0.02, 0, x0 + f, T / 2, h, TEAK); m.box(x0 + w - f, -T / 2 - 0.02, 0, x0 + w, T / 2, h, TEAK); m.box(x0, -T / 2 - 0.02, h - f, x0 + w, T / 2, h, TEAK)   # teak architrave
    _chajja(m, L / 2, w + 0.5, h + 0.18, 0.7); m.box(x0 - 0.1, -T / 2 - 0.4, 0, x0 + w + 0.1, -T / 2 - 0.02, 0.12, GRANITE)                                           # chajja + granite step
    return [m.finish(1.0)], {"opening": {"x0": x0, "x1": x0 + w, "height": h}}

def wall_in_window(p, seed):
    ow, oh, sill = 1.2, 1.2, 0.9; x0 = (L - ow) / 2; x1 = x0 + ow; z0 = sill; z1 = sill + oh; m = Mesh("wall_in_window_2m"); _skin(m, p, [(x0, x1, z0, z1)])
    f = 0.05; yf = 0.0   # frame/glass sit toward the interior face -> ~0.1 m reveal on the exterior
    for (a, b, c, d) in ((x0, x1, z0, z0 + f), (x0, x1, z1 - f, z1), (x0, x0 + f, z0, z1), (x1 - f, x1, z0, z1)): m.box(a, yf, c, b, yf + 0.07, d, TEAK)
    mid = (x0 + x1) / 2; m.box(mid - 0.02, yf, z0, mid + 0.02, yf + 0.07, z1, TEAK); m.box(x0 + f, yf + 0.03, z0 + f, x1 - f, yf + 0.04, z1 - f, GLASS)
    _, _, STEEL = _pal(p); yg = -T / 2 + 0.02                                                                                                               # steel grille (vertical bars + two rails)
    for i in range(1, 12): m.box(x0 + i * ow / 12 - 0.01, yg, z0 + 0.03, x0 + i * ow / 12 + 0.01, yg + 0.02, z1 - 0.03, STEEL)
    for z in (z0 + 0.03, (z0 + z1) / 2, z1 - 0.05): m.box(x0, yg - 0.005, z, x1, yg + 0.03, z + 0.02, STEEL)
    m.box(x0 - 0.06, -T / 2 - 0.08, z0 - 0.05, x1 + 0.06, -T / 2, z0, GRANITE)                                                                              # granite sill
    _chajja(m, L / 2, ow + 0.5, z1 + 0.12, 0.55)
    return [m.finish(1.0)], {"opening": {"x0": x0, "x1": x1, "z0": z0, "z1": z1}}

def wall_in_louver(p, seed):
    """Ventilation window (bathroom/stair): fixed teak louvres instead of glass; opening 0.9 x 1.2 m."""
    ow, oh, sill = 0.9, 1.2, 1.1; x0 = (L - ow) / 2; x1 = x0 + ow; z0 = sill; z1 = sill + oh; m = Mesh("wall_in_louver_2m"); _skin(m, p, [(x0, x1, z0, z1)])
    m.box(x0, 0.0, z0, x0 + 0.05, 0.08, z1, TEAK); m.box(x1 - 0.05, 0.0, z0, x1, 0.08, z1, TEAK)
    n = 8
    for i in range(n): m.obox((x0 + x1) / 2, 0.04, z0 + 0.08 + i * (oh - 0.16) / (n - 1), ow - 0.1, 0.12, 0.015, TEAK, rx=-35)
    _chajja(m, L / 2, ow + 0.4, z1 + 0.1, 0.45); m.box(x0 - 0.05, -T / 2 - 0.06, z0 - 0.04, x1 + 0.05, -T / 2, z0, GRANITE)
    return [m.finish(1.0)], {}

def wall_in_shopfront(p, seed):
    """Ground-floor shop opening 1.8 x 2.35 m with the roller-shutter box and a fictional sign band (no lettering) above; shutter assumed raised."""
    PW, ACC, STEEL = _pal(p); x0, x1, h = 0.1, 1.9, 2.35; m = Mesh("wall_in_shopfront_2m"); _skin(m, p, [(x0, x1, 0, h)], plinth=False)
    m.box(x0, -T / 2 - 0.25, h, x1, -T / 2, h + 0.3, CORR)                               # roller-shutter housing
    m.box(0.0, -T / 2 - 0.1, h + 0.0, L, -T / 2 - 0.03, H - 0.02, ACC)                   # sign band
    m.box(x0, -T / 2 - 0.3, 0, x1, -T / 2 - 0.02, 0.1, GRANITE)                          # threshold step
    for x in (0.0, L - 0.2): m.box(x, -T / 2 - 0.06, 0, x + 0.2, T / 2, h, RCC)          # RCC pilasters at the module edges
    return [m.finish(1.0)], {"opening": {"x0": x0, "x1": x1, "height": h}}

def column_in(p, seed):
    m = Mesh("column_in"); m.box(-0.15, -0.15, 0, 0.15, 0.15, H, p.get("plaster", "g15_in_plaster_white")); m.box(-0.18, -0.18, 0, 0.18, 0.18, 0.45, PLINTH); m.box(-0.18, -0.18, H - 0.14, 0.18, 0.18, H, RCC)
    return [m.finish(1.0)], {}

def band_in(p, seed):
    m = Mesh("band_in_2m"); PW, ACC, _ = _pal(p); m.box(0, -T / 2 - 0.05, 0, L, 0, 0.2, RCC); m.box(0, 0, 0, L, T / 2, 0.2, INT); return [m.finish(1.0)], {}

def balcony(p, seed):
    """Cantilevered RCC balcony slab 2.0 x 1.2 m with steel railing (posts at 0.25 m + top rail). Top of slab at z=0, projects toward -Y."""
    _, _, STEEL = _pal(p); m = Mesh("balcony_in_2m"); d = 1.2; y0 = -T / 2 - d
    m.box(0, y0, -0.16, L, -T / 2, 0, RCC); m.box(0, y0 - 0.03, -0.2, L, y0, 0.0, RCC)
    for i in range(9): x = i * L / 8; m.box(min(max(x - 0.02, 0), L - 0.04), y0 + 0.02, 0, min(max(x - 0.02, 0), L - 0.04) + 0.04, y0 + 0.06, 0.95, STEEL)
    for k in (0, 1):
        for i in range(1, 5): y = -T / 2 - i * (d - 0.06) / 5; m.box(k * (L - 0.04), y, 0, k * (L - 0.04) + 0.04, y + 0.04, 0.95, STEEL)
    m.box(0, y0 + 0.0, 0.92, L, y0 + 0.08, 0.98, STEEL); m.box(0, y0, 0.92, 0.06, -T / 2, 0.98, STEEL); m.box(L - 0.06, y0, 0.92, L, -T / 2, 0.98, STEEL)
    return [m.finish(1.0)], {}

def parapet(p, seed):
    """Roof parapet segment 2.0 m, 0.95 m high, with coping and a drain scupper; exterior in plaster wash, interior RCC."""
    PW, _, _ = _pal(p); m = Mesh("parapet_in_2m")
    m.box(0, -0.075, 0, L, 0, 0.95, PW); m.box(0, 0, 0, L, 0.075, 0.95, RCC); m.box(-0.0, -0.1, 0.95, L, 0.1, 1.02, RCC); m.box(0.8, -0.12, 0.02, 1.0, -0.075, 0.12, "g15_in_steel_painted")
    return [m.finish(1.0)], {}

def roof_flat(p, seed):
    m = Mesh("roof_flat_2m"); m.box(0, 0, 0, L, L, 0.2, RCC); m.box(0, 0, -0.2, L, L, 0, INT); return [m.finish(1.0)], {}

def roof_tile(p, seed):
    span = p.get("span", 8.0); rise = p.get("rise", 2.2); oh = 0.4; m = Mesh("roof_tile_in_2x8")
    m.prism_gable(0, L, -oh, span + oh, 0, rise, TILE, INT); m.box(0, -oh - 0.02, -0.08, L, -oh + 0.04, 0.12, RCC)   # fascia
    return [m.finish(1.0)], {}

def roof_sheet(p, seed):
    span = p.get("span", 8.0); rise = p.get("rise", 1.0); oh = 0.3; m = Mesh("roof_sheet_in_2x8"); m.prism_gable(0, L, -oh, span + oh, 0, rise, CORR, INT); return [m.finish(1.0)], {}

def water_tank(p, seed):
    m = Mesh("water_tank_in"); m.box(-0.5, -0.5, 0, 0.5, 0.5, 0.35, RCC); m.cylinder(0, 0, 0.35, 1.35, 0.55, BLACK, 20); m.cylinder(0, 0, 1.35, 1.45, 0.3, BLACK, 16)
    return [m.finish(1.0)], {}

def headroom(p, seed):
    PW, _, _ = _pal(p); m = Mesh("headroom_in"); m.box(0, 0, 0, 2.0, 2.0, 2.3, PW); m.box(-0.1, -0.1, 2.3, 2.1, 2.1, 2.45, RCC); m.box(0.5, -0.02, 0, 1.4, 0.0, 2.0, TEAK)
    return [m.finish(1.0)], {}

def porch(p, seed):
    """Open veranda bay 2.0 x 2.0 m projecting toward -Y: granite plinth floor, two round columns, RCC beam + canopy slab."""
    PW, _, _ = _pal(p); m = Mesh("porch_in_2m"); m.box(0, -2.0, -0.15, L, -T / 2, 0.05, GRANITE)
    for x in (0.15, L - 0.15): m.cylinder(x, -1.85, 0.05, H, 0.13, PW, 14); m.box(x - 0.2, -2.05, 0.05, x + 0.2, -1.65, 0.2, PLINTH)
    m.box(0, -2.05, H, L, -1.65, H + 0.25, RCC); m.box(0, -2.05, H + 0.25, L, -T / 2, H + 0.32, RCC)
    return [m.finish(1.0)], {}

def ac_unit(p, seed):
    m = Mesh("ac_unit_in"); m.box(0, 0, 0, 0.85, 0.35, 0.6, "g15_in_plaster_white"); m.cylinder(0.42, 0.0, 0.08, 0.1, 0.0, "g15_in_steel_painted", 4) if False else None
    for i in range(6): m.box(0.1, -0.02, 0.1 + i * 0.07, 0.75, 0.0, 0.12 + i * 0.07, "g15_in_steel_painted")
    return [m.finish(1.0)], {}

def door_leaf_in(p, seed):
    """Teak panelled door leaf 1.0 x 2.05 m, hinge at x=0 (same placement contract as E1.1 A-0008)."""
    m = Mesh("door_leaf_in"); m.box(0, -0.02, 0, 1.0, 0.02, 2.05, TEAK)
    for (a, b, c, d) in ((0.12, 0.45, 0.2, 0.95), (0.55, 0.88, 0.2, 0.95), (0.12, 0.45, 1.1, 1.9), (0.55, 0.88, 1.1, 1.9)): m.box(a, -0.03, c, b, -0.02, d, TEAK); m.box(a, 0.02, c, b, 0.03, d, TEAK)
    m.box(0.88, 0.02, 0.98, 0.96, 0.06, 1.02, "g15_metal"); m.box(0.88, -0.06, 0.98, 0.96, -0.02, 1.02, "g15_metal")
    return [m.finish(1.0)], {}

def floor_slab_tile(p, seed):
    m = Mesh("floor_slab_tile_2m"); m.box(0, 0, -0.001, L, L, 0.0, TILEF); m.box(0, 0, -0.2, L, L, -0.001, INT); return [m.finish(1.0)], {}

CATALOG_IN = {
    "A-0201": ("wall_in_solid_2m", wall_in_solid, {}), "A-0202": ("wall_in_door_2m", wall_in_door, {}), "A-0203": ("wall_in_window_2m", wall_in_window, {}),
    "A-0204": ("wall_in_louver_2m", wall_in_louver, {}), "A-0205": ("wall_in_shopfront_2m", wall_in_shopfront, {}), "A-0206": ("column_in", column_in, {}),
    "A-0207": ("band_in_2m", band_in, {}), "A-0208": ("balcony_in_2m", balcony, {}), "A-0209": ("parapet_in_2m", parapet, {}), "A-0210": ("roof_flat_2m", roof_flat, {}),
    "A-0211": ("roof_tile_in_2x8", roof_tile, {}), "A-0212": ("roof_sheet_in_2x8", roof_sheet, {}), "A-0213": ("water_tank_in", water_tank, {}), "A-0214": ("headroom_in", headroom, {}),
    "A-0215": ("porch_in_2m", porch, {}), "A-0216": ("ac_unit_in", ac_unit, {}), "A-0218": ("door_leaf_in", door_leaf_in, {}), "A-0219": ("floor_slab_tile_2m", floor_slab_tile, {}),
}
