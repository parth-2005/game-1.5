# E1.2 — Gate B review package
Branch `e1.2/visual-and-scale` (cut from `e1/asset-pipeline`; baseline tag `e1.1-baseline` and `main` untouched). Evidence images: `docs/gate_b/`. Generated tables: `docs/E1_2_GATE_B_TABLES.md` (reproducible from raw data). Raw benchmark data: `benchmarks/E12_*.csv` + `benchmarks/raw/` (local). Per the owner's direction new measurements are **60 FPS at 1080p, capped**; earlier data (incl. uncapped diagnostics) is preserved. All numbers: RTX 4050 Laptop 6 GB, i7-13620H, 16 GB RAM, Fedora, Unity 6000.6.12f1 Mono/Vulkan, release builds, MSAA 4x, 4096 shadow map, physics 60 Hz.

## 1. Executive summary
**Recommendation: REVISE (not FAIL).** The *pipeline and engineering* are validated and recommended; the *visual bar* (mean ≥ 3.5, no category < 3) is **not yet met** (agent self-score 2.9, E1.1 baseline 1.8), and the furniture-placement target (< 20 % degraded) is **not met**. No blocker prevents closing both gaps inside E1-style work; E2 should not start until the owner accepts the revision plan in §10.
- **Pipeline (PASS):** one reproducible chain — CC0 PBR materials + procedural Blender kit → merged shell per building → Unity prefabs → navmesh bake → automated verification and captures. 12/12 seeded buildings of four kinds (bungalow, house, shop-with-flats, 4-storey apartment; 8×12–12×14 m; 1–4 storeys; flat-RCC or clay-tile roofs; balconies, porches, shopfronts) verified for room reachability and doorway passability; the **whole E1.1 suite (35 tests) plus 12 new physical-walk tests pass**.
- **Performance (PASS at 60 FPS):** with kit-v2 merged shells, **100 buildings hold 60 FPS (p99 16.7–16.8 ms) even with every interior active and all room lights shadowed**; merged shell + inactive interiors costs ≈ 0.9–1.1 ms main thread at 100 buildings; exterior-only ≈ 0.6–0.7 ms. GPU 4.4–7.4 ms of 16.7 ms, RSS ≤ 1.1 GB, VRAM +≈ 650–710 MB. Capped runs do not show unlimited scalability; headroom is estimated from GPU/CPU thread times, not inferred from FPS.
- **Asset routes (four-way, accepted Unity-ready assets, same finishing for all):** licensed CC0 **3/3**, detailed Blender **2/3**, procedural primitives **0/3**, AI (SDXL + TripoSR + cleanup) **0/3**. SF3D: environment solved, **blocked by 6 GB VRAM** (OOM). Recommended pipeline is **per category** (§7), not universal.
- **Visual (REVISE):** large gain over E1.1 (silhouette, façade depth, identity, variety); remaining gaps are weathering, interior dressing, and street/ground context. Lighting alone does not close them (2×2 experiment).
- **Gaps in original E1 (tracked separately):** G-a licensed model **closed** (3 CC0 models through the full pipeline); G-b round trip **partially closed** (Blender→FBX→Blender 14/14 geometry match; no Unity→Blender exporter available, so Unity-side edits do not round-trip); G-c revision-time granularity **partially closed** (per-step timings now logged; human revision time still qualitative).

## 2. Workstream results
| WS | Result | Status |
|---|---|---|
| WS0 draw calls | 5,000 draws for one furnished E1.1 house = per-frame, multi-pass; 85 % shadow casters; **8 shadowed room lights = 74 %**; SRP Batcher works (off: +30 % main thread); cascades/MSAA ≈ 0 effect on counts. `docs/E1_2_WS0_WS1_RESULTS.md` | PASS |
| WS1 scalability | E1.1 modular: ≤ 50 buildings at 60 FPS; merged shell: 100. **Kit v2** (rebuilt on merged shells): 100 at 60 FPS in all 3 representations on 3 routes (24 + 9 runs, 1 trial × 15 s each — limitation) | PASS (single-trial caveat) |
| WS2 identity/kit | 18 façade modules, 20 materials (9 new CC0 Indian-architecture sets; colour washes share textures), grime decals (no collider), 12 buildings, before/after sheet | PARTIAL (visual bar not met) |
| WS3 pipeline comparison | §6; CoACD collision; LODs; manifest/licence gate extended to AI rows | PASS (data) / see verdicts |
| WS4 variation + furniture | variation PASS; furniture target FAIL: original 4×4 m rooms 79 % degraded (E1.1: 92 %), revised footprints 35 % (bungalow 0 %, apartment 20 %, house 42 %, shop 60 %); **required items skipped 0 %** in 200 layouts | PARTIAL |
| WS5 lighting 2×2 | asset quality dominates; improved lighting (tri-light + grade) is subtle and darkens interiors; tri-light/grade cost ≈ 0 at 60 FPS; **SSAO not integrated** (programmatic renderer-feature add broke player rendering → reverted) | PASS (experiment) / SSAO open |

## 3. Before/after vs E1.1 (same lighting and cameras)
`docs/gate_b/before_after.jpg`, `lineup_front.jpg`, `lineup_back.jpg`, `kit_v2_details.jpg`, `interiors_exteriors_v2.jpg`, `e11_house_sheet.jpg` (E1.1 baseline).

## 4. Visual rubric (agent self-score; owner is authoritative) — see tables file
Mean **E1.2 2.86 vs E1.1 1.79**. Categories below 3: weathering (2.5), interior dressing (2.0). **Criterion (mean ≥ 3.5, none < 3): NOT MET.** Views presented: exterior 2–5 m and 15–30 m, interior rooms, close-ups, 12-building lineup, 2×2. No cherry-picking: weaker views (flat interiors, E1.1 furniture, placeholder ground) are included.

## 5. Performance summary (60 FPS cap; p99 ≤ 18.5 ms = hold)
Kit v2, Stress2 scene (12 building variants): see `E12_ws2.csv`. M (all interiors active, shadowed lights) / J (merged + inactive interiors) / E (exterior-only) at 100 buildings: p99 16.7–16.8 / 16.8 / 16.8 ms; main thread 2.7–4.0 / 0.9–1.1 / 0.6–0.7 ms; render thread ≤ 2.6 / ≤ 0.5 / ≤ 0.3 ms; GPU 4.8–7.4 / 4.8–5.8 / 5.6 ms; draw calls ≤ 17 k / ≤ 4.3 k / ≤ 2.4 k; RSS ≤ 1.1 GB; VRAM +650–710 MB. Thermal: no throttle flags in any capped run. Lighting elements at 50 buildings: ≤ 0.1 ms effect (within noise). **Not measured:** uncapped throughput for kit v2 (owner direction), long soak, streaming hitches of interior activation, occlusion culling, NPC/physics load.

## 6. Four-way comparison (table in `E1_2_GATE_B_TABLES.md`; image `four_way_comparison.jpg`)
Findings: **D (licensed)** — best quality at near-zero cost (≈ 0.2 s import + 7–10 s CoACD, 0 failures), limited by what libraries contain and by style fit. **B (detailed Blender)** — good for simple/medium hard-surface props with art-direction control; one self-inflicted failure (subdivision modifier on thin boxes) cost one iteration. **A (primitives)** — blockout quality only; fine for LOD2/background. **C (AI)** — 22 s image + 1.7 s mesh + 1–8 s cleanup + 8–50 s CoACD per asset, fully automatic *after* image selection, but 0/3 accepted: blobby topology, thin parts lost, no PBR (albedo bake only), 548 k raw tris, orientation/scale arbitrary, LOD1/2 sometimes not reduced, and the pipeline needed segmentation work (two failed attempts before GrabCut). First-pass acceptance: A 0/3, B 1/3 (2/3 after one fix), C 0/3, D 3/3. Reproducibility: SDXL/TripoSR are seed-deterministic on one machine/version (not hash-verified across versions). Resource use: SDXL 5.3 GB VRAM / 8.4 GB RAM (OOM-killed once at 7.7 GB until made two-phase), TripoSR 2.4 GB VRAM, SF3D > 5.7 GB (does not fit). **SF3D:** isolated py3.11/cu126 env works; weights load; inference OOM at 216 MiB allocation (fp32 3.9 GB weights + activations); bf16 breaks dtype; 512² bake no help → *hardware blocker, not pursued further per time-box*. **Not evaluated:** SDXL for tileable textures/façade sheets; AI for textures on procedural geometry (the hybrid the plan encouraged).

## 7. Recommended production pipeline by asset category
| Category | Recommended route | Why / conditions |
|---|---|---|
| Building shells | procedural kit → **merged shell per building** (Blender), instanced **interior group** activated by proximity | 100 buildings at 60 FPS with large headroom; deterministic; variation by parameters |
| Distant/unenterable buildings | exterior-only merged shell (same generator, `--exterior-only`) | ≈ free at any count |
| Furniture/props with existing equivalents | **licensed CC0 (Poly Haven etc.) first**, same finishing script | 3/3 accepted; verify licence per asset; style-fit review |
| Culturally specific props/architecture details (jali, almirah, chajja, shutters, rolling shutters) | **detailed Blender (route B)** kit parts | not in libraries; scripted + reusable |
| Blockout/background clutter | procedural primitives (A) | cheap, LOD2-grade only |
| Materials | CC0 PBR (ambientCG) + tinted variants + decals | 28 sets, shared textures |
| AI | **hold**: not for 3D props now (0/3); revisit for textures/concept art once SDXL texture tests are done; keep SF3D for hardware with ≥ 8–12 GB | licensing trail already in place |

## 8. Licensing and provenance
Licence gate green (106 manifest rows, 0 violations); breakdown and model-dependency licences in the tables file. Commercial-use notes: CC0 sets/models unrestricted; AI rows require attribution-free but provenance-recorded outputs (TripoSR MIT; SDXL OpenRAIL++-M use restrictions; SF3D revenue clause < US$1M; Objaverse CC-BY training-data provenance risk acknowledged); Hunyuan3D-2 rejected (EU/UK/KR); reference images (12) are private, git-ignored, not production assets.

## 9. Hardware feasibility (RTX 4050 6 GB / 16 GB RAM)
Runtime: **feasible** — 60 FPS with 100 active-shell buildings and ≥ 9 ms GPU headroom at 1080p. Authoring: Blender/Unity batch fast (whole v2 regeneration ≈ 2 min); SDXL and TripoSR feasible with offload/two-phase; **RAM is the pinch point** (SDXL peaked 8.4 GB; close browsers during model runs); SF3D infeasible; SSAO integration unresolved; no thermal issues in capped runs (uncapped E1.1 diagnostics showed SW thermal flags).

## 10. Known limitations, failed experiments, blockers, and proposed revisions
Failed/rejected: flood-fill segmentation (halo "slab" artefact); rembg (extra weights); torchmcubes/xatlas builds on Py3.14; stair ramp proxy (E1.1); subdivision on thin boxes; SF3D OOM; SSAO programmatic feature (NRE in player); a stuck-wait shell loop and a pkill self-match (process bugs, no data impact). Limitations: single 15 s trial per configuration, identical-copy buildings (favours batching), no baked occlusion, proximity interior activation hitch not measured, geometry still box-massed, ground placeholder, furniture still E1.1 blocky, weathering subtle, no street context.
**Proposed revision (E1.3, bounded, before E2):** (1) swap furniture for licensed/Blender props and add an interior-dressing kit (fans, curtains, switchboards, false ceiling/cove lights); (2) weathering pass (rust/peel/biological growth overlays; 2–3 more decal families) + street context kit (compound walls, gates, kerbs, poles/wires) + replace the ground plane; (3) furniture solver: leaf-aware door keep-outs / pocket doors / compact dining variants, re-measure on original 4×4 m rooms; (4) SDXL texture/façade-sheet test and the hybrid route; (5) SSAO via the Editor-supported path; (6) 3-trial, 60 s repeats of the key WS1 configurations and a 60-minute soak. Estimated agent effort ≈ 1–1.5 working days; owner review ≈ 30–45 min.

## 11. Estimated production effort for scaling the selected pipeline
Machine time per building: layout 0.04 s + shell 0.2 s + Unity verify 0.3 s. Authoring effort (agent): new façade module ≈ 10–20 min; new building kind ≈ 1–2 h (layout rules + tests); licensed prop ≈ 3–5 min each (search + import + collider + prefab); detailed Blender prop ≈ 15–30 min each; AI prop ≈ 1–2 min machine + selection time and ≈ 0 accepted yield today. A town of ~50 unique-looking buildings needs ≈ 6–8 building kinds/variants and ≈ 150–250 props → ≈ 3–5 agent-days of production plus owner art review, dominated by prop acquisition/placement and weathering, not by machine time.

## 12. Acceptance-criteria verdicts
| Criterion (approved) | Verdict |
|---|---|
| E1.1 regression suite green; licence gate 0 violations; deterministic regeneration; every variant passes door/stairs/room/navmesh checks | **PASS** (35 + 12 walks; 106 rows; 12/12) |
| AI assets recorded with model/licence/seed/prompt | **PASS** |
| WS0 explains draw calls; WS1 matrix with fixed vs incremental cost | **PASS** (single-trial caveat) |
| A–D scored on the 8 criteria incl. production-efficiency fields | **PASS** (cost efficiency estimated; AI texture route untested) |
| Visual rubric (mean ≥ 3.5, none < 3), ≥ 12-building believable lineup | **REVISE** (2.86; lineup coherent) |
| Furniture degradation < 20 % incl. original 4×4 m rooms, no enlarging rooms as the fix | **FAIL** (79 % / 35 %; 0 % required skipped) |
| Lighting 2×2 separating asset vs lighting effects | **PASS** |
| Original-E1 gaps G-a / G-b / G-c | **PASS / PARTIAL / PARTIAL** |
| **Overall** | **REVISE** — proceed to the bounded E1.3 in §10, then E2 on approval |

## 13. Recommendation for E2 and later stages
After E1.3, start E2 with: the merged-shell + proximity-interior + exterior-only tiers as the district representation; licensed-first props; the kit-v2 generator for building kinds; benchmark gate = 60 FPS p99 ≤ 18.5 ms with ≥ 30 % frame-budget headroom; NPC/physics added incrementally against that budget. No E2/E3 work without explicit owner approval.
