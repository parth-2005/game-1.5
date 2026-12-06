#!/usr/bin/env python3
"""E1.2 parametric building layout (Indian-style kit v2) -> JSON in UNITY coordinates. Generalises house_layout.py (E1.1 baseline, untouched) while keeping its guarantees:
conflict-free door swings, door keep-outs, 0.7 m aisles, stairs with a landing, all rooms reachable. Kinds: house, shop (shop + flats), apartment, bungalow.
Footprint W x D = (Nx*2) x (Nz*2) m, Nx in 4..6, Nz in 5..7 (8x10 .. 12x14 m); 1-4 storeys; only ground (+ first if 2 storeys with stairs) are enterable, higher storeys are 'blind' (solid fill behind windows).
Usage: building_layout.py --seed N [--kind house|shop|apartment|bungalow] [--rooms-only-4x4] --out file.json"""
import argparse, json, math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import rng, door_geom, _hit, DIRS   # tested E1.1 helpers

S, M = 3.0, 2.0
PLASTERS = ["g15_in_plaster_white", "g15_in_plaster_ochre", "g15_in_plaster_teal", "g15_in_plaster_rose", "g15_in_plaster_cream", "g15_in_plaster_sky"]
STEELS = ["g15_in_steel_painted", "g15_in_steel_blue"]
FABRICS = ["g15_fabric", "g15_in_fabric_maroon", "g15_in_fabric_green", "g15_in_fabric_beige", "g15_in_fabric_grey"]
KINDS = {  # footprint choices, storeys, roof choices, features
    "house":     dict(nx=(4, 5, 6), nz=(5, 6, 7), storeys=(2,),     roofs=("flat", "tile"),  balcony=True,  porch=0.3, shopfront=False),
    "shop":      dict(nx=(4, 5, 6), nz=(5, 6),    storeys=(2, 3),   roofs=("flat",),         balcony=True,  porch=0.0, shopfront=True),
    "apartment": dict(nx=(5, 6),    nz=(6, 7),    storeys=(3, 4),   roofs=("flat",),         balcony=True,  porch=0.0, shopfront=False),
    "bungalow":  dict(nx=(5, 6),    nz=(5, 6),    storeys=(1,),     roofs=("tile",),         balcony=False, porch=1.0, shopfront=False),
}

def plan_doors(r, Nx, Nz, enter, stairs):
    for attempt in range(3000):
        front_k = r.choice([k for k in (1, 2, 3) if k <= Nx - 2]); back_k = r.choice([0, Nx - 1]); doors = []
        def D(st, x, z, yaw, tag, fixed=None): doors.append((st, x, z, yaw, fixed if fixed is not None else r.choice([-1, 1]), tag))
        D(0, front_k * M + 0.5, 0, 0, ("front", front_k), -1); D(0, Nx * M - back_k * M - 0.5, Nz * M, 180, ("back", back_k), -1)
        if stairs: D(0, 1 * M + 0.5, 4, 0, ("g_z4", 1))                                   # hall|living (hall is east of the stairs)
        else: D(0, 1 * M + 0.5, 4, 0, ("g_z4", 1))
        kk = r.choice(list(range(2, Nx))); D(0, kk * M + 0.5, 4, 0, ("g_z4", kk))        # kitchen|study
        k1 = r.choice([0, 1]); k2 = r.choice(list(range(3, Nz))); D(0, 4, k1 * M + 0.5, 270, ("g_x4", k1)); D(0, 4, k2 * M + 0.5, 270, ("g_x4", k2))
        if enter == 2:
            k3 = r.choice(list(range(2, Nx))); D(1, 0.5, 4, 0, ("u_z4", 0)); D(1, 1 * M + 0.5, 4, 0, ("u_z4", 1)); D(1, k3 * M + 0.5, 4, 0, ("u_z4", k3))
            k4 = r.choice(list(range(3, Nz))); D(1, 4, k4 * M + 0.5, 270, ("u_x4", k4))
        geo = [door_geom(d[1], d[2], d[3], d[4]) for d in doors]; bad = False
        for i in range(len(doors)):
            for j in range(len(doors)):
                if i == j or doors[i][0] != doors[j][0]: continue
                if _hit(geo[i][0], geo[j][1]) or (i < j and _hit(geo[i][0], geo[j][0])): bad = True; break
            if bad: break
        if not bad: return front_k, back_k, doors
    raise RuntimeError("no conflict-free door plan")

def build(seed, kind=None, fixed_rooms=False):
    r = rng(seed, "bld"); kind = kind or r.choice(["house", "house", "shop", "apartment", "bungalow"]); K = KINDS[kind]
    Nx, Nz = (4, 5) if fixed_rooms else (r.choice(K["nx"]), r.choice(K["nz"])); St = r.choice(K["storeys"]); roof = r.choice(K["roofs"])
    enter = 2 if St >= 2 else 1; stairs = enter == 2; W, D = Nx * M, Nz * M
    pal = dict(plaster=r.choice(PLASTERS), accent=r.choice([p for p in PLASTERS if True]), steel=r.choice(STEELS)); P = []; lights = []
    def add(asset, x, y, z, yaw=0.0, **kw): P.append({"asset": asset, "pos": [round(x, 4), round(y, 4), round(z, 4)], "yaw": yaw % 360, **kw})
    front_k, back_k, DOORS = plan_doors(r, Nx, Nz, enter, stairs); swing = {d[5]: d[4] for d in DOORS}
    sides = {"front": ((0, 0), (1, 0), 0, Nx), "right": ((W, 0), (0, 1), 270, Nz), "back": ((W, D), (-1, 0), 180, Nx), "left": ((0, D), (0, -1), 90, Nz)}
    # ---- perimeter, storey by storey ----
    nb = 0
    for st in range(St):
        y = st * S
        for name, ((sx, sz), (dx, dz), yaw, cnt) in sides.items():
            kinds = []
            for k in range(cnt):
                if st == 0 and name == "front" and k == front_k: kinds.append("door")
                elif st == 0 and name == "back" and k == back_k: kinds.append("door")
                elif st == 0 and name == "front" and K["shopfront"]: kinds.append("shopfront")
                else:
                    x = r.random(); kinds.append("window" if x < 0.55 else ("louver" if x < 0.68 else "solid"))
            if not any(k in ("window", "shopfront", "door") for k in kinds): kinds[r.randrange(cnt)] = "window"
            # first-floor balcony doors on the front (enterable storey 1 only): 1-2 balconies
            if st == 1 and name == "front" and K["balcony"] and enter == 2:
                for k in r.sample([k for k in range(1, cnt - 1)], min(2 if cnt > 4 else 1, cnt - 2)): kinds[k] = "balcony_door"
            for k, kd in enumerate(kinds):
                x, z = sx + dx * M * k, sz + dz * M * k
                asset = {"solid": "A-0201", "door": "A-0202", "window": "A-0203", "louver": "A-0204", "shopfront": "A-0205", "balcony_door": "A-0202"}[kd]
                add(asset, x, y, z, yaw)
                if kd in ("door", "balcony_door") and (enter == 2 or st == 0):
                    add("A-0218", x + dx * 0.5, y, z + dz * 0.5, yaw, door=True, open_angle=-100)
                if kd == "balcony_door": add("A-0208", x, y, z, yaw)
                elif K["balcony"] and st >= 1 and name in ("front", "back") and kd in ("window",) and (St >= 3 or kind == "apartment") and r.random() < 0.45 and st < St: add("A-0208", x, y, z, yaw)
                # AC unit on some windows' walls
                if kd == "window" and r.random() < 0.18 and name in ("left", "right", "back"):
                    nx_, nz_ = {0: (0, -1), 270: (1, 0), 180: (0, 1), 90: (-1, 0)}[int(yaw)]; add("A-0216", x + dx * 1.2 + nx_ * 0.3, y + 0.5, z + dz * 1.2 + nz_ * 0.3, yaw)
            if st < St - 1: pass
        for k in range(Nx):  # bands between storeys on all sides
            pass
        if st < St - 1:
            for name, ((sx, sz), (dx, dz), yaw, cnt) in sides.items():
                for k in range(cnt): add("A-0207", sx + dx * M * k, y + 2.8, sz + dz * M * k, yaw)
        for cx, cz in ((0, 0), (W, 0), (W, D), (0, D)): add("A-0206", cx, y, cz, 0)
        # floor slabs (stairwell x 0-2, z 4-8 open at storey 1 when stairs exist)
        for i in range(Nx):
            for j in range(Nz):
                if st == 1 and stairs and i == 0 and j in (2, 3): continue
                add("A-0219", i * M, y, j * M, 0)
        if st >= enter: add("BLIND", 0.1, y, 0.1, 0, size=[W - 0.2, 2.8, D - 0.2])
    # ---- interior partitions on enterable storeys ----
    def part(x, z, dx, dz, yaw, tagname, st, cnt):
        y = st * S
        for k in range(cnt):
            tag = (tagname, k); px, pz = x + dx * M * k, z + dz * M * k; isdoor = tag in swing
            add("A-0010" if isdoor else "A-0009", px, y, pz, yaw)
            if isdoor: add("A-0218", px + dx * 0.5, y, pz + dz * 0.5, yaw, door=True, open_angle=100 * swing[tag])
    for st in range(enter): part(0, 4, 1, 0, 0, "g_z4" if st == 0 else "u_z4", st, Nx); part(4, 0, 0, 1, 270, "g_x4" if st == 0 else "u_x4", st, Nz)
    if stairs:
        add("A-0007", 1.9, 0, 4.0 + 15 * 0.23, 180); add("A-0011", 2.05, S, 4.0, 270); add("A-0011", 2.05, S, 6.0, 270); add("A-0011", 0.0, S, 8.05, 0)
    # ---- roof ----
    top = St * S - 0.2
    if roof == "flat":
        for i in range(Nx):
            for j in range(Nz): add("A-0210", i * M, top, j * M, 0)
        for name, ((sx, sz), (dx, dz), yaw, cnt) in sides.items():
            for k in range(cnt): add("A-0209", sx + dx * M * k, top + 0.2, sz + dz * M * k, yaw)
        if r.random() < 0.8: add("A-0213", r.uniform(2.5, W - 2.5), top + 0.2, r.uniform(2.5, D - 2.5), 0)
        if stairs and St >= 2 and r.random() < 0.7: add("A-0214", 0.3, top + 0.2, 4.2, 0)
    else:
        rise = round(1.8 + r.random() * 0.8, 2)
        for k in range(Nx): add("A-0211", k * M, top, 0, 0, roof_rise=rise, roof_span=D)
    if K["porch"] and r.random() < K["porch"]:
        k = front_k if front_k <= Nx - 1 else 1; add("A-0215", k * M, 0, 0, 0)
    # ---- rooms ----
    hallx0 = 2.1 if stairs else 0.1
    ROOMS = {"living": (0.1, 0.1, 3.9, 3.9, 0), "kitchen": (4.1, 0.1, W - 0.1, 3.9, 0), "hall": (hallx0, 4.1, 3.9, D - 0.1, 0), "study": (4.1, 4.1, W - 0.1, D - 0.1, 0)}
    if enter == 2: ROOMS.update({"bed_a": (0.1, 0.1, 3.9, 3.9, 1), "bed_b": (4.1, 0.1, W - 0.1, 3.9, 1), "bed_c": (4.1, 4.1, W - 0.1, D - 0.1, 1), "landing": (2.1, 4.1, 3.9, D - 0.1, 1)})
    if kind == "shop": ITEMS = {"living": ["A-0106", "A-0105?", "A-0105?", "A-0108?"], "kitchen": ["A-0105", "A-0105?", "A-0106?", "A-0108?"], "hall": ["A-0107?"], "study": ["A-0105", "A-0102", "A-0103"]}
    else: ITEMS = {"living": ["A-0104", "A-0105", "A-0108?"], "kitchen": ["A-0106", "dining"], "hall": ["A-0107"], "study": ["A-0105", "A-0102", "A-0103"]}
    ITEMS.update({"bed_a": ["A-0101", "A-0107?", "A-0108?"], "bed_b": ["A-0101", "A-0107?"], "bed_c": ["A-0105", "A-0102", "A-0103"], "landing": ["A-0105", "A-0108?"]})
    FP = {"A-0101": (1.6, 2.0), "A-0102": (1.6, 0.9), "A-0103": (0.45, 0.45), "A-0104": (2.1, 0.9), "A-0105": (0.9, 0.3), "A-0106": (2.4, 0.6), "A-0107": (1.2, 0.63), "A-0108": (0.36, 0.36)}
    AISLE = 0.7; zones = []
    for pl in P:
        if pl.get("door"):
            hx, hy, hz = pl["pos"]; stz = int(round(hy / S)); dd = {0: (1, 0), 270: (0, 1), 180: (-1, 0), 90: (0, -1)}[int(round(pl["yaw"])) % 360]; cx, cz = hx + dd[0] * 0.5, hz + dd[1] * 0.5
            ex, ez = (0.8, 1.1) if dd[0] else (1.1, 0.8); zones.append((stz, cx - ex, cz - ez, cx + ex, cz + ez))
    if stairs: zones.append((0, 0.0, 4.0, 2.1, 8.9)); zones.append((1, 0.0, 4.0, 2.1, 8.4))
    placed = {n: [] for n in ROOMS}; skipped, degraded = [], []
    def box(a, x, z, yaw):
        w, d = FP[a]
        if int(round(yaw)) % 180 == 90: w, d = d, w
        return (x - w / 2, z - d / 2, x + w / 2, z + d / 2)
    def hit(a, b, mm=0.0): return a[0] < b[2] + mm and a[2] > b[0] - mm and a[1] < b[3] + mm and a[3] > b[1] - mm
    def ok(room, bx):
        x0, z0, x1, z1, st_ = ROOMS[room]
        if bx[0] < x0 - 1e-6 or bx[1] < z0 - 1e-6 or bx[2] > x1 + 1e-6 or bx[3] > z1 + 1e-6: return False
        if any(zn[0] == st_ and hit(bx, zn[1:]) for zn in zones): return False
        return not any(hit(bx, o[2], AISLE) for o in placed[room])
    def wall_cand(room, a):
        x0, z0, x1, z1, _s = ROOMS[room]; w, d = FP[a]; side = r.choice("SNWE"); t = r.random()
        if side == "S": return x0 + w / 2 + t * (x1 - x0 - w), z0 + d / 2, 180
        if side == "N": return x0 + w / 2 + t * (x1 - x0 - w), z1 - d / 2, 0
        if side == "W": return x0 + d / 2, z0 + w / 2 + t * (z1 - z0 - w), 270
        return x1 - d / 2, z0 + w / 2 + t * (z1 - z0 - w), 90
    def dining(tx, tz): return [("full", [("A-0102", tx, tz, 0), ("A-0103", tx - .4, tz - .62, 180), ("A-0103", tx + .4, tz - .62, 180), ("A-0103", tx - .4, tz + .62, 0), ("A-0103", tx + .4, tz + .62, 0)]),
                                ("two_chairs", [("A-0102", tx, tz, 0), ("A-0103", tx, tz - .62, 180), ("A-0103", tx, tz + .62, 0)]), ("table_only", [("A-0102", tx, tz, 0)])]
    for room, items in ITEMS.items():
        if room not in ROOMS: continue
        st_ = ROOMS[room][4]; y = st_ * S
        for it in items:
            opt = it.endswith("?"); it = it.rstrip("?"); done = False
            for var in range(3 if it == "dining" else 1):
                for _ in range(300):
                    if it == "dining":
                        x0, z0, x1, z1, _s = ROOMS[room]; label, grp = dining(r.uniform(x0 + 1.0, x1 - 1.0), r.uniform(z0 + 1.0, z1 - 1.0))[var]
                    else: x, z, yw = wall_cand(room, it); grp, label = [(it, x, z, yw)], "full"
                    bxs = [box(a, x, z, yw) for a, x, z, yw in grp]
                    if all(ok(room, b) for b in bxs):
                        for (a, x, z, yw), b in zip(grp, bxs):
                            placed[room].append((a, (x, z, yw), b)); kw = {}
                            if a in ("A-0104", "A-0101", "A-0103"): kw["fabric"] = r.choice(FABRICS)
                            add(a, x, y, z, yw, **kw)
                        if label != "full": degraded.append(f"{room}:dining->{label}")
                        done = True; break
                if done: break
            if not done: (degraded if opt else skipped).append(f"{room}:{it}" + (" (optional, dropped)" if opt else ""))
    for rn, (x0, z0, x1, z1, st_) in ROOMS.items(): lights.append({"pos": [(x0 + x1) / 2, st_ * S + 2.5, (z0 + z1) / 2], "range": 6.0, "intensity": 0.4, "color": [1.0, 0.86, 0.68]})
    return {"seed": seed, "kind": kind, "Nx": Nx, "Nz": Nz, "storeys": St, "enter_storeys": enter, "roof": roof, "footprint_m": [W, D], "palette": pal, "placements": P, "lights": lights,
            "skipped_items": skipped, "degraded": degraded, "rooms": [{"name": n, "x0": v[0], "z0": v[1], "x1": v[2], "z1": v[3], "st": v[4]} for n, v in ROOMS.items()]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--kind", default=None); ap.add_argument("--fixed-rooms", action="store_true"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); d = build(a.seed, a.kind, a.fixed_rooms); json.dump(d, open(a.out, "w"), indent=1, sort_keys=True)
    print(f"{d['kind']:9s} {d['footprint_m'][0]:.0f}x{d['footprint_m'][1]:.0f} m {d['storeys']} st roof={d['roof']:5s} placements={len(d['placements'])} skipped={d['skipped_items']} degraded={len(d['degraded'])}")
