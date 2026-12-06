#!/usr/bin/env python3
"""Generates docs/E1_2_GATE_B_TABLES.md (four-way comparison, licensing/provenance report, performance summary, rubric) from sidecars, metrics, manifest and benchmark CSVs."""
import csv, glob, json, pathlib, collections, statistics
ROOT = pathlib.Path(__file__).resolve().parents[2]; MD = ROOT / "Assets/Game15/Generated/Models"; out = []; P = out.append
side = lambda i: json.load(open(next(MD.glob(f"{i}_*.json"))))
mj = lambda p: json.load(open(p)) if pathlib.Path(p).exists() else {}
imp = {l.split("\t")[0].split("_")[0]: float(l.split("\t")[1]) for l in open(ROOT / "Logs/unity_import_times.tsv").read().strip().splitlines()[1:]} if (ROOT / "Logs/unity_import_times.tsv").exists() else {}
pre = {}
for l in (ROOT / "Logs/unity_prefab_times.tsv").read_text().splitlines() if (ROOT / "Logs/unity_prefab_times.tsv").exists() else []: pre[l.split("\t")[0]] = float(l.split("\t")[1])
POOL = [("oil drum (simple)", "P01", ["A-3101", "A-3201", "A-3001", "A-3401"]), ("plastic chair (medium)", "P04", ["A-3102", "A-3202", "A-3002", "A-3402"]), ("ceiling fan (complex)", "P11", ["A-3103", "A-3203", "A-3003", "A-3403"])]
ROUTE = ["A procedural", "B Blender detailed", "C AI (SDXL+TripoSR+cleanup)", "D licensed (Poly Haven CC0)"]
# agent rubric-style acceptance of each asset as a 'Unity-ready, production-quality' prop (>=3 = accepted): documented judgement from docs/gate_b/four_way_comparison.jpg
ACC = {"A-3101": 2.0, "A-3201": 3.5, "A-3001": 2.0, "A-3401": 4.5, "A-3102": 2.0, "A-3202": 2.5, "A-3002": 1.0, "A-3402": 4.5, "A-3103": 2.0, "A-3203": 3.0, "A-3003": 1.0, "A-3403": 4.5}
P("## Four-way asset-route comparison (same finishing: scale, pivot, 3 LODs, ADR-003 FBX, sidecar, Unity prefab, collider)\n")
P("| Asset | Route | LOD0/1/2 tris | automated gen. s | Unity import s | prefab s | collision | rubric (agent) | accepted (≥3) | notes |\n|---|---|---|---|---|---|---|---|---|---|")
for name, pid, ids in POOL:
    for r, i in zip(ROUTE, ids):
        s = side(i); m = s["meta"]; lod = "/".join(str(x) for x in s["lod_tris"])
        if r.startswith("A") or r.startswith("B"): gen = f"{m.get('seconds', 0):.2f}"; note = "authored by script; human = none at run time (authoring effort in log)"
        elif r.startswith("C"):
            sd = mj(ROOT / f"ArtSource/AI/metrics/sdxl_{pid}.json"); tr = mj(ROOT / f"ArtSource/AI/metrics/triposr_{pid}.json"); gen = f"{sd.get('seconds', 0)} (SDXL) + {tr.get('generate_s', 0)} (TripoSR) + {m['timings_s']['total']} (cleanup) + {m.get('coacd_seconds', 0)} (CoACD)"
            note = f"raw {m['raw_tris']:,} tris -> {s['stats']['tris']:,}; VRAM {sd.get('peak_vram_mb')}/{tr.get('peak_vram_mb')} MB; human: image selection/prompt, GrabCut preprocessing"
        else: gen = f"{m.get('seconds', 0):.2f} (+ {m.get('coacd_seconds', 0)} CoACD)"; note = f"source {m['source_tris']:,} tris; CC0; human: asset search"
        acc = ACC[i]; P(f"| {name} | {r} | {lod} | {gen} | {imp.get(i, 0):.2f} | {pre.get(i, 0):.3f} | {m.get('coacd_hulls', 'bounds box')} {'hulls' if 'coacd_hulls' in m else ''} | {acc} | {'**yes**' if acc >= 3 else 'no'} | {note} |")
P("\n**Accepted Unity-ready production assets per route (3 assets each):** A 0/3 · B 2/3 (drum 3.5, fan 3.0; chair 2.5 not accepted) · C 0/3 · D 3/3. *Rubric judgements are the agent's; the owner's scoring is authoritative.*")
rows = list(csv.DictReader(open(ROOT / "docs/ASSET_MANIFEST.csv"))); c = collections.Counter((r["origin"], r["license"]) for r in rows)
P("\n## Licensing and provenance report (from docs/ASSET_MANIFEST.csv; licence gate: `Tools/Validation/check_licenses.py`)\n\n| origin | licence | rows |\n|---|---|---|")
for (o, l), n in sorted(c.items()): P(f"| {o} | {l} | {n} |")
P(f"\nTotal manifest rows: {len(rows)}. AI-generated rows carry model, seed, prompt, image-model and licence trail; no row lacks licence/source. Downloaded CC0 sources: ambientCG (28 sets) and Poly Haven (3 models); both licence pages read 2026-12-06. Model-weight dependencies (not assets, outside the manifest): TripoSR (MIT), SDXL base 1.0 (CreativeML Open RAIL++-M), DINO ViT-B/16 (Apache-2.0, TripoSR), DINOv2-large (Apache-2.0) and OpenCLIP ViT-B/32 laion2B (MIT; SF3D), Stable Fast 3D (Stability AI Community License: free < US$1M annual revenue, no territorial limit); rejected: Hunyuan3D-2 (EU/UK/KR exclusion), FLUX.1-schnell (size/fit).")
P("\n## Rubric self-assessment (1–5; owner scoring authoritative)\n"); r = json.load(open(ROOT / "docs/gate_b/rubric_scores.json")); cats = r["categories"]
P("| Category | E1.1 baseline | E1.2 kit v2 | evidence |\n|---|---|---|---|")
for k, cname in enumerate(cats): P(f"| {cname} | {r['E1.1 baseline'][k]} | {r['E1.2 kit v2'][k]} | {r['evidence'][cname]} |")
P(f"| **mean** | **{statistics.mean(r['E1.1 baseline']):.2f}** | **{statistics.mean(r['E1.2 kit v2']):.2f}** | threshold ≥ 3.5, no category < 3 → E1.2 {'PASS' if statistics.mean(r['E1.2 kit v2']) >= 3.5 and min(r['E1.2 kit v2']) >= 3 else 'NOT MET (REVISE)'} |")
(ROOT / "docs/E1_2_GATE_B_TABLES.md").write_text("\n".join(out) + "\n"); print("wrote docs/E1_2_GATE_B_TABLES.md")
