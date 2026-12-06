## Four-way asset-route comparison (same finishing: scale, pivot, 3 LODs, ADR-003 FBX, sidecar, Unity prefab, collider)

| Asset | Route | LOD0/1/2 tris | automated gen. s | Unity import s | prefab s | collision | rubric (agent) | accepted (≥3) | notes |
|---|---|---|---|---|---|---|---|---|---|
| oil drum (simple) | A procedural | 104/64/34 | 0.07 | 0.08 | 0.003 | bounds box  | 2.0 | no | authored by script; human = none at run time (authoring effort in log) |
| oil drum (simple) | B Blender detailed | 2474/1753/855 | 0.10 | 0.25 | 0.005 | bounds box  | 3.5 | **yes** | authored by script; human = none at run time (authoring effort in log) |
| oil drum (simple) | C AI (SDXL+TripoSR+cleanup) | 2500/1982/1982 | 22.5 (SDXL) + 2.0 (TripoSR) + 7.74 (cleanup) + 49.77 (CoACD) | 0.35 | 0.005 | 8 hulls | 2.0 | no | raw 548,314 tris -> 2,500; VRAM 5333/2379 MB; human: image selection/prompt, GrabCut preprocessing |
| oil drum (simple) | D licensed (Poly Haven CC0) | 1473/736/294 | 0.16 (+ 8.06 CoACD) | 0.10 | 0.004 | 4 hulls | 4.5 | **yes** | source 1,473 tris; CC0; human: asset search |
| plastic chair (medium) | A procedural | 36/16/13 | 0.03 | 0.07 | 0.003 | bounds box  | 2.0 | no | authored by script; human = none at run time (authoring effort in log) |
| plastic chair (medium) | B Blender detailed | 1078/698/250 | 0.07 | 0.09 | 0.004 | bounds box  | 2.5 | no | authored by script; human = none at run time (authoring effort in log) |
| plastic chair (medium) | C AI (SDXL+TripoSR+cleanup) | 4000/2000/800 | 20.1 (SDXL) + 1.7 (TripoSR) + 2.0 (cleanup) + 17.74 (CoACD) | 0.25 | 0.005 | 8 hulls | 1.0 | no | raw 143,200 tris -> 4,000; VRAM 5333/2379 MB; human: image selection/prompt, GrabCut preprocessing |
| plastic chair (medium) | D licensed (Poly Haven CC0) | 5072/2536/1013 | 0.12 (+ 9.92 CoACD) | 0.22 | 0.005 | 8 hulls | 4.5 | **yes** | source 5,072 tris; CC0; human: asset search |
| ceiling fan (complex) | A procedural | 64/60/34 | 0.03 | 0.11 | 0.003 | bounds box  | 2.0 | no | authored by script; human = none at run time (authoring effort in log) |
| ceiling fan (complex) | B Blender detailed | 1516/918/415 | 0.07 | 0.16 | 0.004 | bounds box  | 3.0 | **yes** | authored by script; human = none at run time (authoring effort in log) |
| ceiling fan (complex) | C AI (SDXL+TripoSR+cleanup) | 8000/4000/1600 | 20.1 (SDXL) + 1.6 (TripoSR) + 1.02 (cleanup) + 7.84 (CoACD) | 0.50 | 0.006 | 8 hulls | 1.0 | no | raw 53,380 tris -> 8,000; VRAM 5333/2379 MB; human: image selection/prompt, GrabCut preprocessing |
| ceiling fan (complex) | D licensed (Poly Haven CC0) | 16356/8178/3271 | 0.22 (+ 6.77 CoACD) | 0.62 | 0.009 | 7 hulls | 4.5 | **yes** | source 16,356 tris; CC0; human: asset search |

**Accepted Unity-ready production assets per route (3 assets each):** A 0/3 · B 2/3 (drum 3.5, fan 3.0; chair 2.5 not accepted) · C 0/3 · D 3/3. *Rubric judgements are the agent's; the owner's scoring is authoritative.*

## Licensing and provenance report (from docs/ASSET_MANIFEST.csv; licence gate: `Tools/Validation/check_licenses.py`)

| origin | licence | rows |
|---|---|---|
| ai-generated | MIT | 3 |
| downloaded | CC0-1.0 | 25 |
| procedural | project-owned | 78 |

Total manifest rows: 106. AI-generated rows carry model, seed, prompt, image-model and licence trail; no row lacks licence/source. Downloaded CC0 sources: ambientCG (28 sets) and Poly Haven (3 models); both licence pages read 2026-12-06. Model-weight dependencies (not assets, outside the manifest): TripoSR (MIT), SDXL base 1.0 (CreativeML Open RAIL++-M), DINO ViT-B/16 (Apache-2.0, TripoSR), DINOv2-large (Apache-2.0) and OpenCLIP ViT-B/32 laion2B (MIT; SF3D), Stable Fast 3D (Stability AI Community License: free < US$1M annual revenue, no territorial limit); rejected: Hunyuan3D-2 (EU/UK/KR exclusion), FLUX.1-schnell (size/fit).

## Rubric self-assessment (1–5; owner scoring authoritative)

| Category | E1.1 baseline | E1.2 kit v2 | evidence |
|---|---|---|---|
| silhouette/massing | 1.5 | 3.0 | lineup_front/back.jpg: 4 building kinds, 8x12..12x14 m, 1-4 storeys, flat parapet + tile roofs, balconies, porches; still box-like massing (no L/T footprints) |
| facade depth & detail | 1.5 | 3.0 | kit_v2_details.jpg: reveals, chajjas, grilles, louvres, granite sills/steps, cornice, plinth; no ornament/relief beyond that |
| material richness | 2.5 | 3.0 | 20 CC0-based materials, 6 colour washes, teak/granite/RCC/tile; no per-instance dirt variation beyond decals |
| weathering/age | 1.5 | 2.5 | grime decals + weathered Plaster007 texture; streaks are subtle; no rust/peeling/biological growth overlays; ground is a placeholder plane |
| interior dressing | 2.0 | 2.0 | tile floors, teak frames, E1.1 blocky furniture (colour variants only); no fans/curtains/switchboards/false-ceiling; licensed/Blender props exist but are not yet placed |
| coherence/identity | 2.0 | 3.5 | consistent western-Indian coastal vocabulary across all kinds; no signage/street furniture/compound walls yet |
| variety across lineup | 1.5 | 3.0 | palette, kind, footprint, roof and balcony variation; still one kit and one proportion system |
| **mean** | **1.79** | **2.86** | threshold ≥ 3.5, no category < 3 → E1.2 NOT MET (REVISE) |
