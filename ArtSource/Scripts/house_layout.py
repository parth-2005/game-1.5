#!/usr/bin/env python3
"""Seeded two-storey house layout -> JSON in UNITY coordinates (x right, y up, z forward; yaw degrees about Y).
Module frame (after the ADR-003 export bake): along +X, exterior face -Z, pivot at module start. Single source of truth for BOTH assembly routes
(Unity modular assembly: Assets/Game15/Editor/Pipeline/HouseGenerator.cs; Blender automation: build_house_blender.py).
Usage: house_layout.py --seed 1 --out ArtSource/layouts/house_01.json"""
import argparse, json, random, hashlib

S = 3.0   # storey height (slab 0.2 + wall 2.8)
N = 4     # modules along X (8 m)
NZ = 5    # modules along Z (10 m): leaves a 2.4 m landing beyond the stair foot
M = 2.0

def rng(seed, key): return random.Random(hashlib.sha256(f"{seed}:{key}".encode()).hexdigest())

# ---- door planning: positions + swing directions, rejecting any configuration where an open leaf (+agent clearance) hits another door's approach ----
DIRS = {0: ((1, 0), (0, 1)), 270: ((0, 1), (-1, 0)), 180: ((-1, 0), (0, -1)), 90: ((0, -1), (1, 0))}   # yaw -> (along d, local +Z normal n) in (x, z)
def _rect(cx, cz, ex, ez): return (cx - ex, cz - ez, cx + ex, cz + ez)
def _hit(a, b): return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]
def door_geom(hx, hz, yaw, sign, agent=0.3):
    """sign=-1: leaf swings toward local +Z (n); +1: toward -Z. Returns (leaf rect inflated by agent, approach rect)."""
    (dx, dz), (nx, nz) = DIRS[int(yaw) % 360]; sw = -sign   # +1 -> along n, -1 -> against n
    lx, lz = hx + nx * sw * 0.5, hz + nz * sw * 0.5                                  # leaf centre (length 1.0 along n)
    ex = abs(nx) * 0.5 + abs(dx) * 0.04; ez = abs(nz) * 0.5 + abs(dz) * 0.04
    leaf = _rect(lx, lz, ex + agent, ez + agent)
    cx, cz = hx + dx * 0.5, hz + dz * 0.5                                              # opening centre
    ex2 = abs(dx) * 0.5 + abs(nx) * 0.6; ez2 = abs(dz) * 0.5 + abs(nz) * 0.6
    return leaf, _rect(cx, cz, ex2, ez2)

def plan_doors(r):
    """Returns dict: (storey, line, k) -> swing sign; also front/back k. Seeded rejection sampling."""
    M_ = 2.0
    for attempt in range(2000):
        front_k = r.choice([1, 2]); back_k = r.choice([0, 3])
        doors = []   # (storey, hx, hz, yaw, sign, tag)
        def D(st, x, z, yaw, tag, fixed=None): doors.append((st, x, z, yaw, fixed if fixed is not None else r.choice([-1, 1]), tag))
        # exterior (ground only), always swing inward (-1)
        D(0, front_k * M_ + 0.5, 0, 0, ("front", front_k), -1); D(0, N * M_ - back_k * M_ - 0.5, NZ * M_, 180, ("back", back_k), -1)
        # ground partitions: z=4 line (yaw 0): hall|living k=1, kitchen|study k in {2,3}; x=4 line (yaw 270): living|kitchen k in {0,1}, hall|study k in {2,3}
        kk = r.choice([2, 3]); D(0, 2 * M_ * 0 + 1 * M_ + 0.5, 4, 0, ("g_z4", 1)); D(0, kk * M_ + 0.5, 4, 0, ("g_z4", kk))
        k1 = r.choice([0, 1]); k2 = r.choice([3, 4]); D(0, 4, k1 * M_ + 0.5, 270, ("g_x4", k1)); D(0, 4, k2 * M_ + 0.5, 270, ("g_x4", k2))
        # upper: stairs->bed A k=0 fixed, landing|bed A k=1, bed B|bed C k in {2,3}; x=4 line: landing|bed C k in {2,3}
        k3 = r.choice([2, 3]); D(1, 0.5, 4, 0, ("u_z4", 0)); D(1, 1 * M_ + 0.5, 4, 0, ("u_z4", 1)); D(1, k3 * M_ + 0.5, 4, 0, ("u_z4", k3))
        k4 = r.choice([3, 4]); D(1, 4, k4 * M_ + 0.5, 270, ("u_x4", k4))
        # the two ground doors on the x=4 line must not share a module, same for z=4
        geo = [door_geom(d[1], d[2], d[3], d[4]) for d in doors]; bad = False
        for i in range(len(doors)):
            for j in range(len(doors)):
                if i == j or doors[i][0] != doors[j][0]: continue
                if _hit(geo[i][0], geo[j][1]) or (i < j and _hit(geo[i][0], geo[j][0])): bad = True; break
            if bad: break
        if not bad: return front_k, back_k, doors
    raise RuntimeError("no conflict-free door plan found")

def build(seed):
    r = rng(seed, "layout"); P = []; lights = []
    def add(asset, x, y, z, yaw=0.0, **kw): P.append({"asset": asset, "pos": [round(x, 4), round(y, 4), round(z, 4)], "yaw": yaw % 360, **kw})

    # perimeter: start corner, direction vector, yaw (see module docstring for derivation)
    sides = {"front": ((0, 0), (1, 0), 0, N), "right": ((N*M, 0), (0, 1), 270, NZ), "back": ((N*M, NZ*M), (-1, 0), 180, N), "left": ((0, NZ*M), (0, -1), 90, NZ)}
    front_door_k, back_door_k, DOORS = plan_doors(r)
    swing = {d[5]: d[4] for d in DOORS}   # tag -> sign
    for storey in range(2):
        y = storey * S
        for name, ((sx, sz), (dx, dz), yaw, cnt) in sides.items():
            kinds = []
            for k in range(cnt):
                if storey == 0 and name == "front" and k == front_door_k: kinds.append("door")
                elif storey == 0 and name == "back" and k == back_door_k: kinds.append("door")
                else: kinds.append("window" if r.random() < 0.62 else "solid")
            if "window" not in kinds: kinds[r.randrange(cnt)] = "window"
            for k, kind in enumerate(kinds):
                x, z = sx + dx * M * k, sz + dz * M * k
                asset = {"solid": "A-0001", "door": "A-0002", "window": "A-0003"}[kind]
                add(asset, x, y, z, yaw)
                if kind == "door":
                    # hinge 0.5 m along the module, opens toward the interior (negative yaw swing about Y)
                    hx, hz = x + dx * 0.5, z + dz * 0.5
                    add("A-0008", hx, y, hz, yaw, door=True, open_angle=-100)
        if storey == 0:
            for name, ((sx, sz), (dx, dz), yaw, cnt) in sides.items():
                for k in range(cnt): add("A-0012", sx + dx * M * k, 2.8, sz + dz * M * k, yaw)   # closes the slab gap on the exterior
        for cx, cz in ((0, 0), (N*M, 0), (N*M, NZ*M), (0, NZ*M)): add("A-0004", cx, y, cz, 0)
        # slabs (top face at y); upper storey omits the stairwell modules (x 0-2, z 4-8)
        for i in range(N):
            for j in range(NZ):
                if storey == 1 and i == 0 and j in (2, 3): continue   # stairwell x 0-2, z 4-8
                add("A-0005", i * M, y, j * M, 0)
    # interior partitions
    def part(x, z, dx, dz, yaw, tagname, st, cnt):
        y = st * S
        for k in range(cnt):
            tag = (tagname, k); px, pz = x + dx * M * k, z + dz * M * k
            isdoor = tag in swing
            add("A-0010" if isdoor else "A-0009", px, y, pz, yaw)
            if isdoor: add("A-0008", px + dx * 0.5, y, pz + dz * 0.5, yaw, door=True, open_angle=100 * swing[tag])
    part(0, 4, 1, 0, 0, "g_z4", 0, N); part(4, 0, 0, 1, 270, "g_x4", 0, NZ)
    part(0, 4, 1, 0, 0, "u_z4", 1, N); part(4, 0, 0, 1, 270, "u_x4", 1, NZ)
    # stairs: 15 steps (riser 0.20, tread 0.23, run 3.45), ascend toward -Z, footprint x 0.1-1.9, z 4.0-7.45 (yaw 180), top step flush with upper slab.
    # The foot (z 7.45) opens onto a 2.4 m landing: a straight stair needs free floor beyond its foot to be enterable (found by the E1 traversal test).
    add("A-0007", 1.9, 0, 4.0 + 15 * 0.23, 180)
    add("A-0011", 2.05, S, 4.0, 270); add("A-0011", 2.05, S, 6.0, 270); add("A-0011", 0.0, S, 8.05, 0)   # guard rails along the stairwell edges
    rise = round(2.0 + r.random() * 1.0, 2)
    for k in range(N): add("A-0006", k * M, 2 * S - 0.2, 0, 0, roof_rise=rise, roof_span=NZ * M)

    # ---- furniture: seeded constraint placement (against walls, door keep-outs, aisle clearance) ----
    FP = {"A-0101": (1.6, 2.0), "A-0102": (1.6, 0.9), "A-0103": (0.45, 0.45), "A-0104": (2.1, 0.9), "A-0105": (0.9, 0.3),
          "A-0106": (2.4, 0.6), "A-0107": (1.2, 0.63), "A-0108": (0.36, 0.36)}      # (extent along local X, along local Z)
    AISLE = 0.7   # > agent diameter (0.6 m): narrower aisles create pockets agents cannot enter (found by the variation test)
    ROOMS = {  # name: (x0, z0, x1, z1, storey) inner faces
        "living": (0.1, 0.1, 3.9, 3.9, 0), "kitchen": (4.1, 0.1, 7.9, 3.9, 0), "hall": (2.1, 4.1, 3.9, 9.9, 0), "study": (4.1, 4.1, 7.9, 9.9, 0),
        "bed_a": (0.1, 0.1, 3.9, 3.9, 1), "bed_b": (4.1, 0.1, 7.9, 3.9, 1), "bed_c": (4.1, 4.1, 7.9, 9.9, 1), "landing": (2.1, 4.1, 3.9, 9.9, 1)}
    # trailing "?" = optional: may be dropped when it does not fit (recorded in "degraded"); everything else is required
    ITEMS = {"living": ["A-0104", "A-0105", "A-0108?"], "kitchen": ["A-0106", "dining"], "hall": ["A-0107"], "study": ["A-0105", "A-0102", "A-0103"],
             "bed_a": ["A-0101", "A-0107?", "A-0108?"], "bed_b": ["A-0101", "A-0107?"], "bed_c": ["A-0105", "A-0102", "A-0103"], "landing": ["A-0105", "A-0108?"]}
    zones = []   # (storey, x0, z0, x1, z1) keep-outs around every door: opening width 1.3 x (swing 0.9 + 0.1) either side
    for pl in P:
        if pl.get("door"):
            yaw = pl["yaw"]; hx, hy, hz = pl["pos"]; st = 1 if hy > 1 else 0
            dx, dz = {0: (1, 0), 270: (0, 1), 180: (-1, 0), 90: (0, -1)}[int(round(yaw)) % 360]
            cx, cz = hx + dx * 0.5, hz + dz * 0.5
            half_a, half_n = 0.8, 1.1
            ex, ez = (half_a, half_n) if dx else (half_n, half_a)
            zones.append((st, cx - ex, cz - ez, cx + ex, cz + ez))
    zones.append((0, 0.0, 4.0, 2.1, 8.9)); zones.append((1, 0.0, 4.0, 2.1, 8.4))   # stair run + foot landing / stairwell + rail
    placed = {n: [] for n in ROOMS}; skipped = []
    def box(asset, x, z, yaw):
        w, d = FP[asset]; 
        if int(round(yaw)) % 180 == 90: w, d = d, w
        return (x - w/2, z - d/2, x + w/2, z + d/2)
    def hit(a, b, m=0.0): return a[0] < b[2] + m and a[2] > b[0] - m and a[1] < b[3] + m and a[3] > b[1] - m
    def ok(room, boxes):
        x0, z0, x1, z1, st = ROOMS[room]
        for bx in boxes:
            if bx[0] < x0 - 1e-6 or bx[1] < z0 - 1e-6 or bx[2] > x1 + 1e-6 or bx[3] > z1 + 1e-6: return False
            if any(zn[0] == st and hit(bx, zn[1:]) for zn in zones): return False
            if any(hit(bx, o[2], AISLE) for o in placed[room]): return False
        return True
    def wall_candidate(room, asset):
        x0, z0, x1, z1, st = ROOMS[room]; w, d = FP[asset]; side = r.choice("SNWE"); t = r.random()
        if side == "S": x = x0 + w/2 + t * (x1 - x0 - w); return x, z0 + d/2, 180
        if side == "N": x = x0 + w/2 + t * (x1 - x0 - w); return x, z1 - d/2, 0
        if side == "W": z = z0 + w/2 + t * (z1 - z0 - w); return x0 + d/2, z, 270
        z = z0 + w/2 + t * (z1 - z0 - w); return x1 - d/2, z, 90
    degraded = []
    def dining_groups(tx, tz):
        return [("full", [("A-0102", tx, tz, 0), ("A-0103", tx - 0.4, tz - 0.62, 180), ("A-0103", tx + 0.4, tz - 0.62, 180), ("A-0103", tx - 0.4, tz + 0.62, 0), ("A-0103", tx + 0.4, tz + 0.62, 0)]),
                ("two_chairs", [("A-0102", tx, tz, 0), ("A-0103", tx, tz - 0.62, 180), ("A-0103", tx, tz + 0.62, 0)]),
                ("table_only", [("A-0102", tx, tz, 0)])]
    for room, items in ITEMS.items():
        st = ROOMS[room][4]; y = st * S
        for it in items:
            optional = it.endswith("?"); it = it.rstrip("?")
            placed_ok = False
            for variant in range(3 if it == "dining" else 1):
                for _ in range(300):
                    if it == "dining":
                        x0, z0, x1, z1, _s = ROOMS[room]; tx = r.uniform(x0 + 1.0, x1 - 1.0); tz = r.uniform(z0 + 1.0, z1 - 1.0)
                        label, grp = dining_groups(tx, tz)[variant]
                    else:
                        x, z, yaw = wall_candidate(room, it); grp = [(it, x, z, yaw)]; label = "full"
                    boxes = [box(a, x, z, yw) for a, x, z, yw in grp]
                    if all(ok(room, [bx]) for bx in boxes):
                        for (a, x, z, yw), bx in zip(grp, boxes): placed[room].append((a, (x, z, yw), bx)); add(a, x, y, z, yw)
                        if label != "full": degraded.append(f"{room}:dining->{label}")
                        placed_ok = True; break
                if placed_ok: break
            if not placed_ok:
                (degraded if optional else skipped).append(f"{room}:{it}" + (" (optional, dropped)" if optional else ""))
    for (x, z, y) in ((2, 2, 0), (6, 2, 0), (3, 7, 0), (6, 7, 0), (2, 2, S), (6, 2, S), (3, 7, S), (6, 7, S)):
        lights.append({"pos": [x, y + 2.5, z], "range": 6.0, "intensity": 0.4, "color": [1.0, 0.86, 0.68]})
    return {"seed": seed, "footprint_m": [N*M, NZ*M], "storeys": 2, "roof_rise": rise, "placements": P, "lights": lights, "skipped_items": skipped, "degraded": degraded,
            "rooms": [{"name": n, "x0": v[0], "z0": v[1], "x1": v[2], "z1": v[3], "st": v[4]} for n, v in ROOMS.items()]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); a = ap.parse_args()
    d = build(a.seed); json.dump(d, open(a.out, "w"), indent=1, sort_keys=True); print("placements", len(d["placements"]), "skipped", d["skipped_items"], "degraded", d["degraded"], "->", a.out)
