# Experiment Log

Entry format: **Hypothesis → Method → Result → Decision**, plus agent time, human review time, blockers. Failures are logged too. Research questions R1–R7 per `GAME_1_5_SPEC.md` §3.

## Research question status

| ID | Question | Status | Evidence |
|---|---|---|---|
| R1 | Usable 3D assets from agents? | **PARTIAL (pending G1)** | E1: repeatable source→prefab pipeline for procedural assets (17 kit assets + merged shell), 23 automated tests; visual quality self-assessed ≈ L1.5–L2⁻, human verdict pending |
| R2 | Convincing complex scenes? | NOT TESTED | — |
| R3 | Believable characters? | NOT TESTED | — |
| R4 | Living world scales? | NOT TESTED | — |
| R5 | Cinematics? | NOT TESTED | — |
| R6 | Systems coexist efficiently? | NOT TESTED | — |
| R7 | Workflow scales economically? | **PARTIAL (early data)** | E1 variation: 12/12 valid variants at ≈0.7 s machine time each; visual variety low; cost ledger starts at E1 (no paid assets) |

## Entries

### 2026-12-06 — M0: Planning
- **Method:** Environment audit (read-only), spec review, plan submitted.
- **Result:** Plan approved with amendments (see `PLAN.md` §2).
- **Decision:** Proceed to E0. Agent time: audit + plan only. Human review: plan review.
- **Open at start:** TerraBlock Editor still running at 2026-12-06 audit (RAM 5.4 GiB available); owner to close before Unity work.

### 2026-12-06 — E0: Foundation
- **Hypothesis:** A clean checkout can reproduce an empty-scene baseline (build, tests, benchmark) on this Fedora/hybrid-GPU machine with documented steps.
- **Method:** Unity project from the URP template (Forward+, Input System), asmdef layout, `Game15.Benchmark` in-player harness (CLI-driven, CSV/JSON output), `Tools/{build_linux,run_tests}.sh`, `Tools/Benchmarks/bench.py` (nvidia-smi sampling, throttle decoding, ledger), seeded PRNG, deterministic baseline scene generator. Baseline: 3×120 s (10 s warm-up), uncapped and 60 FPS cap, release Mono build, Vulkan, 1920×1080 windowed, AC power, `performance` platform profile, TerraBlock Editor closed (a TerraBlock player build was still running, ~0.6 GB RSS).
- **Result: PASS.**
  - Unity 6000.6.12f1 licence works in batchmode (log notes "Access token is unavailable; failed to update" but licence resolves). Packages resolved from the registry: Timeline, Cinemachine 3.x, AI Navigation, Memory Profiler, Test Framework.
  - Player picks **NVIDIA RTX 4050 on Vulkan** by default (hybrid graphics is not a problem). FrameTimingManager supplies CPU and GPU times; render counters (draw calls, tris) and GC-alloc counters are available in release builds.
  - 7 tests green (6 EditMode, 1 PlayMode) via CLI. Clean clone (commit 7d34628): tests + build in 2m14s, player exits 0 on NVIDIA.
  - Baseline (`bench/E0-baseline`, commit b1f0a99): uncapped median 965 FPS, p99 1.81 ms, 1% low 552 FPS, worst-1% mean 511 FPS, 0 spikes; capped 60 FPS: avg 59.99, p99 16.72 ms, 0 spikes, GPU ~3.7 ms. Draw calls 13, tris ~2.9 k, GC alloc 0 B/frame, process RSS ~510–580 MB, VRAM delta ~170 MB (over idle desktop).
  - Throttle: bit 0x20 (SW thermal slowdown) was seen in the uncapped run only (GPU pinned at ~965 FPS); not seen at the 60 FPS cap. Uncapped numbers are flagged `throttle_concerning`. Capped runs are the reliable headroom reference.
- **Failed/changed approaches:**
  1. FrameTimingManager returned garbage GPU times (~2e9 ms) in some frames → filter to 0<t<1000 ms and report valid sample count.
  2. Rebuilding regenerated the tracked scene with new random fileIDs (byte-different, semantically identical) → builds no longer regenerate scenes; added a semantic-signature determinism test.
  3. IMGUI debug panel allocates every frame and polluted the GC counters → hidden during `-g15-bench` unless `-g15-panel`.
- **Limitations:** Mono backend (IL2CPP pending, installed before final E8). Windowed 1080p under Wayland/XWayland session; compositor effects not isolated. Draw/tri counters are for an empty scene. Quality level 0 = "PC" in the Standalone build (Mobile level is excluded).
- **Decision:** E0 accepted on automated criteria; E0 has no mandatory human gate. Merge to `main`, proceed to E1.
- **Agent time:** ~45 min wall-clock including the ~14 min benchmark run (git timestamps 12:34→12:59 plus setup). **Human review time:** 0 (TerraBlock Editor close only).

### 2026-12-06 — E1: Asset pipeline and furnished two-storey house (awaiting G1)
- **Hypothesis:** An agent can produce a source→FBX→prefab pipeline that yields a furnished, enterable, collision-correct two-storey house with PBR materials, regenerable and varied by seed, and we can compare Blender-automated vs Unity-modular assembly.
- **Method:** Procedural Blender kit (`g15bl`: 12 architecture modules, 8 furniture/props incl. 2 LOD chains, orientation probe) → explicit FBX + JSON sidecars → Unity postprocessor/material builder/prefab generator → house assembly from one seeded layout JSON (route A: Unity instancing; route B: Blender merged shell with welded verts). 10 CC0 PBR sets from ambientCG (licence page verified), repacked to URP maps. Automated captures (15 views, turntables, variant sheet) inspected by the agent. Tests: 16 EditMode + 7 PlayMode (both routes) + licence gate + 12-seed variation test.
- **Result (automated): PASS on all technical criteria; creative approval pending G1.**
  - 0 missing materials/references, scale checks pass (wall 2.8×2.0×0.2 m, riser 0.20 m, door 2.05 m), LODs present, textures correctly imported, licence gate 0 violations (32 manifest rows: 10 downloaded CC0, 22 procedural; no AI assets).
  - Physical traversal: from outside to all 8 rooms on both floors incl. stairs, all 10 doors passable, closed door blocks / open door passes — both routes. Idempotent regeneration: whole pipeline ≈ 2 min; scene regeneration is semantically identical.
  - **Route comparison (static):** modular = 177 renderers, 22.2 k tris, 24 unique meshes (1.17 MB), 123 mesh colliders, 470 KB prefab; Blender shell = 52 renderers, 21.2 k tris, 14 meshes (2.63 MB, 2.2× memory), 1 mesh collider, 130 KB prefab. Authoring: layout 0.04 s + Blender 0.4 s + Unity import/prefab ≈ 25 s + scene/bake ≈ 16 s (B) vs ≈ 17 s (A). Modular = flexible, cheap per-variant memory, many draw calls/colliders; merged shell = far fewer draws/colliders but higher mesh memory and no per-module culling/instancing (GPU time equal within ~8%). Recommendation: modular instancing for repeated building kits (E2), merged shells only for unique hero buildings.
  - **Variation (R7):** 12 seeds, 12/12 valid (all rooms reachable, all doorways passable, no required item skipped); ≈ 0.04 s layout + 0.2 s Unity (bake + verify) + 0.4 s Blender each; 11/12 needed a graceful degradation (4→2 chairs/table only, optional lamps/wardrobes dropped) → furnished density is limited by door keep-outs in 4×4 m rooms. Visually the 12 houses are consistent but **barely distinguishable** (same footprint, brick, silhouette; only windows, door position, roof pitch vary).
  - **Benchmarks** (standalone Mono/Vulkan, RTX 4050, 1080p windowed, MSAA 4x, 4096 shadow map, soft shadows, shadowed room lights, physics 60 Hz; 3×30 s, 6 s warm-up; commit 086fedc; no throttling, no frame > 50 ms). Software caps hit 100 % of frames in budget at 24/30/60 FPS in all four scenarios (p99 41.8 / 33.4 / 16.7 ms; 1% low 23.9 / 29.9 / ≥59.7). Best GPU-cost estimate (60 FPS cap, least down-clocked): modular exterior 3.9 ms, interior 4.9 ms; Blender shell 4.2 / 5.2 ms of a 16.7 ms budget. Draw calls (incl. shadow passes): modular 5141 / 2485, Blender 1389 / 867 (exterior/interior); triangles 222 k / 141 k vs 469 k / 408 k. RSS 630–720 MB; VRAM +485–500 MB over idle. Limitation: capped runs show headroom, not throughput; GPU ms at 24/30 FPS are inflated by down-clocking, and the CPU frame time reads as the cap (CPU headroom not yet separated; E2 will add per-thread timing). Quality-first changes are therefore affordable here; they must be re-tested at district density.
  - **Vsync finding:** display-synced 60 Hz (vsync 1) is *worse* than a software 60 FPS cap on this Wayland/XWayland setup: p99 18.0–18.3 ms, 1% low 54.6–55.6, worst trial 66.6 % in budget (modular interior) and 84.7 % (Blender interior, frames pacing at 30 ms). 24 FPS cannot be display-synced on a 60 Hz panel. Recommendation: software cap, vsync off, until the human checks for tearing/judder (compositor already prevents tearing in windowed mode).
- **Failed / revised approaches (what broke and what fixed it):**
  1. Capture tool: first frame black (texture streaming) → warm-up render + streaming off; cameras placed inside a wardrobe → per-room collision-free camera selection.
  2. Exporter axes: Unity maps FBX to (−x, z, −y) regardless of settings → bake 180° rotation; ADR-003.
  3. Navigation, five wrong theories before the data showed the causes: (a) default agent radius 0.5 m vs 0.9 m doors → agent 0.3 m; (b) carving obstacles for open leaves closed the doorway; (c) hand-placed furniture parked in door approaches → constraint-based furniture placement; (d) adjacent doors swinging into each other → door-plan solver; (e) **stair foot against the back wall was physically un-enterable** → 8×10 m footprint with a 2.4 m landing; native step bake works only with that landing (ramp proxy tried and discarded). Doors 1.1 m opening / 1.0 m clear; fully open leaf collider disabled.
  4. 0.45 m furniture aisles created agent-unreachable pockets → 0.7 m; variation test caught it (9/12 variants failed initially).
  5. Test harness: CharacterController `minMoveDistance` discards tiny moves at ~1 kHz batch frame rates; `skipped` fixed-frame loops; path time budget too short. Not asset bugs.
  6. Uncapped benchmarks were run first and discarded on owner direction (24/30/60 targets, quality over fps).
- **Limitations / not yet tested:** visual quality judgement; source of the roof/plaster/metal look (single fabric colour); no SSAO/GI (E5); ground is a placeholder plane; Mono not IL2CPP; 30-s benchmark trials (120 s later); 3 downloaded materials unused variety; no AI/generative route yet (deferred); original character/rig not part of E1.
- **Effort:** agent ≈ 3.3 h wall-clock (13:03–16:21) incl. ≈ 75 min of benchmark runs and ≈ 20 min paused at the owner's request; ≈ 25 distinct debug/iteration loops, 0 asset-quality interventions by the human. Human time so far: 2 direction messages; G1 review budget 15–20 min.
- **Decision:** Hold at **G1**. Branch `e1/asset-pipeline` not yet merged to `main`; tag `bench/E1-house` created. Awaiting ACCEPT / REVISE / DEFER.

### 2026-12-06 — G1 human review of E1: **REVISE**
- **Owner decision:** REVISE. Do not merge E1 to `main`; do not start E2/E3. Engineering foundation (tests, licensing gate, traversal, route comparison, reproducibility, benchmark method) is appreciated and preserved as the **E1.1 baseline** (git tag `e1.1-baseline` = commit 8e64724; benchmark tag `bench/E1-house`).
- **Why withheld:** visual quality (≈ L1.5–L2⁻, well below commercial open-world level; ambition reference ≈ GTA IV environmental fidelity) and rendering scalability not sufficiently established. Observed shortcomings: simplistic geometry/silhouette, little architectural depth/detail, weak material variation/weathering, flat window/door depth, uniform furniture materials, placeholder surfaces, insufficient variation across 12 buildings, no coherent architectural identity. Lighting (AO/GI) to be investigated but must not substitute for asset quality.
- **Style guide:** L1/L2/L3 approved in principle as an evaluation framework; specific levels pending visual review.
- **New work (E1.2):** draw-call investigation; 1/10/25/50/100-building scalability experiment (capped *and* uncapped); asset-pipeline comparison A procedural / B Blender components / C generative AI / D licensed professional assets; architectural variation and 4×4 m furniture limits; visual references + proposed acceptance threshold. Generative AI exploration approved (no purchases/subscriptions/credits without approval). Plan to be reviewed before implementation: `docs/E1_2_PLAN.md`.
- **Correction to the E1 report:** "peaks at about 5,100 draw calls" was imprecise: the figure is the **mean per-frame** `Draw Calls Count` over the recording (not a peak, not accumulated), and includes shadow-caster draws. Whether it reflects real submission overhead is part of E1.2 WS0.
- **Human review time recorded:** G1 review (duration not reported).

### 2026-12-06 — E1.2 plan APPROVED WITH AMENDMENTS (G1 still open)
- **Owner direction:** fictional western-Indian coastal urban identity (flexible era), GTA IV primary benchmark + Sleeping Dogs/Mafia II; reference board of ~12 (private, git-ignored); rubric 1–5 with pass mean ≥ 3.5 / no category < 3; WS0/WS1 amended (empty baseline, separate main/render/GPU, uncapped + 60 FPS priority across the matrix, thermal monitoring with cooldown repeats); generative AI approved (venv + packages now, weights after Gate A dossier); Poly Haven/Kenney/Quaternius approved per-asset, ≥ 1 professional-quality model required; furniture solver must also pass on original 4×4 m rooms; lighting 2×2 approved; original-E1 gaps tracked separately (G-a licensed model, G-b Unity→Blender round trip, G-c revision-time granularity).
- **Done (no implementation of E1.2 workstreams):** reference board folder + `docs/REFERENCE_BOARD.md` (6/12 supplied), `docs/STYLE_BIBLE.md`, plan amendments + Gate A package incl. model dossier; isolated venv `Tools/ai/venv` (torch 2.13+cu130 CUDA OK, diffusers 0.43, transformers 5.26, trimesh, coacd; no weights).
- **Verified model facts (read 2026-12-06):** TripoSR MIT, ~6 GB VRAM default; SDXL OpenRAIL++-M, ungated; SF3D Community License with US$1M revenue clause and HF account gate; FLUX.1-schnell Apache-2.0 but 12B and gated; **Hunyuan3D-2 licence is invalid in EU/UK/South Korea and prohibits using outputs there (§5c) → rejected for production.** E1.1 baseline (`e1.1-baseline`) untouched; `main` untouched.

### 2026-12-06 — E1.2 WS0 + WS1 measurements collected (analysis write-up pending); benchmark direction update
- **Owner direction:** from now on new runs are **60 FPS capped only**; nothing already collected is dropped. Gate A approved with the conditions logged in `docs/E1_2_PLAN.md`; reference board 12/12; TripoSR, SDXL and Stable Fast 3D weights downloaded (12 GB of the 25 GB cap; SF3D licence re-read: no territorial restriction, outputs owned by the user, free under US$1M annual revenue).
- **Data:** `benchmarks/E12_ws0.csv` (21 runs, attribution toggles), `benchmarks/E12_ws1.csv` (92 runs: 4 representations × 1/10/25/50/100 buildings × vis/street/enter routes × uncapped + 60 FPS cap), `benchmarks/E12_ws1j.csv` (merged shell + inactive interiors, 60 FPS only). Process notes: two of my shell commands self-matched `pgrep`/`pkill` patterns and stalled or killed my own session; one benchmark set ran the wrong matrix for a minute (killed, data deleted). No benchmark data was affected.
