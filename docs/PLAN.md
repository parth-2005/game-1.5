# Game 1.5 — Implementation Plan

**Status:** Approved 2026-12-06 (with amendments in §2). Authoritative spec: `GAME_1_5_SPEC.md`.
Game 1.5 is a feasibility study, not a game. A failed experiment is a valid result.

## 1. Environment (verified 2026-12-06)

| Item | Value |
|---|---|
| OS | Fedora 44, kernel 7.3.6 |
| CPU / RAM | i7-13620H (16 threads) / 15 GiB, 8 GiB zram swap |
| GPU | RTX 4050 Laptop 6 GB, driver 620.70.10, Vulkan 1.4. Hybrid: Intel iGPU + llvmpipe also exposed. |
| Disk | ~551 GB free |
| Unity | 6000.6.12f1; modules: Linux standalone (Mono), WebGL. Linux IL2CPP to be installed before final benchmarks. |
| Unity CLI | `~/.local/bin/unity` (build/test/run/recompile/pipeline/command) |
| Blender | 5.3.0; FBX/glTF/USD exporters; Cycles OptiX/CUDA on the 4050 |
| Other | git, git-lfs 3.7.1, gh (no push without authorization), Python 3.14 + numpy/PIL, ffmpeg |

Working rules from the environment: 16 GB RAM means Unity Editor, Blender and a Player build never run concurrently. TerraBlock's Editor must be closed during development and benchmarking. TerraBlock is never modified.

Unknowns resolved in E0: Player on NVIDIA device; Personal licence in batchmode; package availability (Cinemachine, Timeline, Addressables, AI Navigation, Test Framework, Memory Profiler); FrameTimingManager GPU timings on Linux Vulkan (else "unavailable").

## 2. Owner decisions and amendments

1. CC0 downloads from Poly Haven, ambientCG, Kenney, Quaternius, OpenGameArt approved. Provenance and per-asset licence verification mandatory.
2. Generative AI assets deferred until after G1; revisit based on procedural/existing asset quality.
3. Linux IL2CPP module install approved (before final benchmarking).
4. Owner closes TerraBlock Editor during Game 1.5 work.
5. `master` → `main`; spec committed.
6. Setting: neutral contemporary small town, semi-realistic PBR.

Amendments:
- **Visual quality reference levels** defined explicitly (see §6, `docs/STYLE_GUIDE.md`): target semi-realistic environments; a small cinematic-quality scene is a stretch experiment.
- **Automated visual capture:** screenshots, asset turntables, fixed-camera comparisons, short animation/cinematic recordings; agent inspects them before requesting human review where supported.
- **Production scalability:** measure variation and throughput of asset production, not single assets: production time, iteration time, human interventions, visual consistency.
- **Determinism:** semantic determinism, stable asset IDs, stable Unity GUIDs. Identical binary hashes not required where exporter metadata prevents it.
- **Two scenarios:** open small-town environment and a compact dense-urban stress test.
- **Licensing verification is a mandatory acceptance gate** for every milestone.
- **Transferability:** reusable systems/tools designed to move to Game 1 selectively, with no dependency on experimental scenes (separate assemblies, no scene references).
- **Provenance classes** in manifest and final report: `downloaded`, `procedural`, `manual`, `ai-generated`.
- **Frame statistics:** p99 frame time and worst-1% statistics reported separately, with documented definitions (see `BENCHMARK_PROTOCOL.md`).
- **No over-engineering** of experimental infrastructure that does not serve a research question. Each tool must name the question (R1–R7) it serves.

## 3. Architecture

- Unity project at repo root; URP Forward+; Input System; assemblies: `Game15.Core`, `.World`, `.Characters`, `.NPC`, `.Interaction`, `.Cinematics`, `.AudioUI`, `.Benchmark`, `.Editor` (editor-only), `.Tests`.
- Reusable layer (`Core`, `Benchmark`, `NPC` logic, persistence, editor generators) must not reference scenes or experiment content. Experiment content lives in `Assets/Game15/Scenes` / `Prefabs` / `Art`.
- ScriptableObject/JSON config; persistent state as plain C# data with stable string IDs, versioned JSON saves; seeded custom PRNG for all generation.
- No ECS/Jobs/Burst until profiling justifies. Decisions recorded as ADRs in `docs/DECISIONS.md`.

| Decision | Default | Revisit if |
|---|---|---|
| Export format | Explicit FBX | glTF package resolves and is compared |
| Controller | `CharacterController` + own state machine | feel problems |
| NPC sim | Plain C# logical sim; `NavMeshAgent` only for active NPCs | profiler data |
| Streaming | Additive scenes; Addressables as comparison | scale doesn't justify |
| Cinematics | Timeline + Cinemachine | package unavailable |
| Benchmarking | In-player harness, CLI-flag driven | — |

Blender owns complex geometry, UVs, rigs, shape keys, animation, LODs, baked textures. Unity owns terrain, prefab assembly, lighting, navmesh, physics, VFX, gameplay, cinematics. Primitives only for blockouts, never final validation.

## 4. Asset production

Pipeline: spec → Blender/Unity generator → validator → explicit export → Unity import post-processor → prefab generation → scene assembly → technical checks → automated visual capture & self-inspection → human review.

- Stable IDs `A-NNNN` in manifest and as Blender custom property; generators update in place (GUIDs preserved); `Generated/` never hand-edited, `Authored/` is for hand edits.
- Acceptance: re-running a generator yields semantically identical assets (geometry stats, material bindings, transforms, UV layout), zero new GUIDs, no duplicates.
- Routes compared: licensed CC0, procedural Blender/Unity, generative AI (deferred past G1).
- Scalability experiment (E1/E2): generate N building/prop variants from parameters; record time per variant, iteration time, human interventions, consistency.
- Provenance column `origin` ∈ {downloaded, procedural, manual, ai-generated}.
- Characters: two CC0 rigged humanoids as controls; original procedural humanoid tested separately.

## 5. Milestones

Dependencies: E0 → E1 → **G1**; then E2 ∥ E3; E4 needs E2+E3; E5 needs E2; E6 needs E3, E5, E4 persistence; E7 needs E2, E4; E8 needs all. Benchmark harness is built in E0.

Every milestone also requires: licensing verified (gate), manifest updated, tests green, EXPERIMENT_LOG entry, runnable build, human checklist.

| ID | Scope | Automated acceptance | Human gate |
|---|---|---|---|
| E0 | Repo, toolchain, URP, tests, logging, Linux build, benchmark harness, debug controls, capture tooling | Clean checkout → documented steps → Linux build launches, exit 0; Player.log shows NVIDIA; empty-scene baseline 3×120 s with CSV/JSON; EditMode+PlayMode via CLI | none (5 min optional) |
| E1 | Modular kit, furnished 2-storey house, working door, ≥1 original procedural + ≥1 licensed reference asset, textures, LODs, colliders, round-trip, regeneration, Blender-vs-Unity comparison, variation test | 0 missing materials/refs; scale checks (door ~2.0 m, ceiling 2.4–3.0 m, riser 0.15–0.20 m); scripted walk reaches all rooms; idempotent regeneration; manifest licences verified | **G1** 15–20 min |
| E2 | Open small-town street→district + compact dense-urban scenario; terrain, roads, interiors, foliage, water, signage, decals, props, occlusion, LODs, instancing | Density sweep 25/50/100%; occlusion A/B; navmesh connectivity to all POIs; counts reported | **G2** 15 min |
| E3 | Controller, camera, 2 humanoids, retarget, blend trees, IK, sit, door, facial shapes, lip sync | Rig/avatar validation; Animator graph reachability; scripted stairs/slopes/camera tests; same clip on both characters | **G3** 15 min |
| E4 | Data-driven NPCs, schedules, nav, sim LOD, persistence | 10/25/50/100 (200 opt.); bounded path work; blocker recovery; save/load state-hash equality; bounded memory | with E5 → **G4** |
| E5 | Day/night, shadows, rain/fog, particles, wind, reflections, post, sprites, decals, UI, audio | Per-effect cost isolation; quality tiers; overdraw/atlas data | **G4** 15 min |
| E6 | 60–90 s cinematic, dialogue, one choice/two outcomes | Duration; skip/interrupt/replay; state restore; persistence; audio presence; sync tolerance | **G5** 10 min |
| E7 | Regions, async streaming, persistent IDs, teleport stress | ~200 teleports; no dup IDs/missing refs; flat memory; latency/spike stats | **G6** 10 min |
| E8 | Integrated scenarios, 60-min soak, baseline repeat, verdict | Same seed/route; no crash/growth; baseline within 10%; RQ statuses | **G7** 30–45 min |

Stretch (after E2/E5, only if budget allows): small cinematic-quality scene.

## 6. Visual quality reference levels

Defined in `docs/STYLE_GUIDE.md` (created in E1, approved at G1). Tiers: **L1 blockout**, **L2 game-ready semi-realistic (target)**, **L3 cinematic (stretch)**. Each with texel density, poly/material budgets, lighting setup, and reference screenshots. Every asset/scene tagged with its level.

## 7. Benchmarking and validation

See `docs/BENCHMARK_PROTOCOL.md`. Summary: standalone Linux Vulkan, 1920×1080, warm-up + ≥3×120 s, capped-60 and uncapped, median/worst trial. Frame statistics: average FPS; p95 and p99 frame time; **1% low FPS = 1000 / p99 frame time**; **worst-1% mean FPS = mean FPS over the slowest 1% of frames** (reported separately). RSS/PSS vs system memory; dedicated VRAM via nvidia-smi at 1 Hz; throttle reasons. Unsupported counters recorded as `unavailable`. Editor overhead separate.

## 8. Effort (estimates, not a schedule)

Actual agent time, human review time and blockers are logged per experiment. Human review budget: ~5 min E0, 15–20 G1, 15 G2, 15 G3, 15 G4, 10 G5, 10 G6, 30–45 G7.

## 9. Repository and branching

Layout per `README.md`. Branches: `main` + `eN/<topic>` merged after each gate; tags `gate/Gn`, `bench/<id>`. LFS for binaries. No remote push without authorization. Commits end with the required Co-Authored-By trailer.

## 10. Risks (see `docs/RISKS.md`)

RAM pressure; hybrid GPU; original-character quality; style inconsistency across sources; CC0 provenance errors; package availability; human review bottleneck; thermal throttling; infrastructure creep.

## 11. Autonomy policy

Proceed autonomously between gates. Stop only for: genuine blockers, permissions not yet granted (paid assets/APIs, accounts, uploads, pushes), and subjective quality reviews (G1–G7).
