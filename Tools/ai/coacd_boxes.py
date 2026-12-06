#!/usr/bin/env python3
"""CoACD convex decomposition of a cleaned asset -> compound BoxCollider list (hull AABBs) written back to the sidecar meta (Unity coords: x, y=up, z). Usage (venv): coacd_boxes.py MESH.fbx? uses trimesh from the FBX via glb"""
import sys, json, pathlib, numpy as np, trimesh, coacd
p = pathlib.Path(sys.argv[1]); side = json.load(open(sys.argv[2])); m = trimesh.load(str(p), force="mesh"); import time; t = time.time()
parts = coacd.run_coacd(coacd.Mesh(m.vertices, m.faces), threshold=0.08, max_convex_hull=8, preprocess_mode="auto", seed=1)
boxes = []
for v, f in parts:
    mn, mx = np.min(v, 0), np.max(v, 0); c, s = (mn + mx) / 2, (mx - mn)
    boxes += [float(c[0]), float(c[2]), float(c[1]), float(s[0]), float(s[2]), float(s[1])]   # builder (x,y,z) -> Unity (x,z,y)
side["meta"]["collider_boxes"] = boxes; side["meta"]["coacd_hulls"] = len(parts); side["meta"]["coacd_seconds"] = round(time.time() - t, 2)
json.dump(side, open(sys.argv[2], "w"), indent=2, sort_keys=True); print("hulls", len(parts), "boxes", len(boxes) // 6, "s", side["meta"]["coacd_seconds"])
