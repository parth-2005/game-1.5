# Game 1.5 — Open World Feasibility Lab
**Project charter and technical requirements | v1.0 | 6 December 2026**

## 1. Mandate for Claude Code
Read this entire specification before making changes. This is an intermediate research and engineering project, not a game for sale, a story prototype, or an extension of TerraBlock. Its purpose is to determine whether an AI-assisted solo developer can produce, integrate and run a convincing conventional 3D open world. Treat this document as requirements, not a fixed implementation plan. Inspect the actual environment, propose architecture and milestone sequencing, identify dependencies and risks, and obtain approval of the plan before implementation. Do not assume access to any external service, paid asset or API. Do not modify TerraBlock.

## 2. Context and constraints
- TerraBlock is a prior voxel-engine experiment; its performance issue is reported fixed by the owner. Its latest implementation has not been inspected for this specification. Do not repeat voxel engineering unless a specific reusable technique is justified.
- Target development machine: Fedora Linux, Intel i7-13620H, RTX 4050 Laptop 6 GB, 16 GB system RAM, 1 TB SSD. Verify actual environment, drivers, free disk and installed tools. Unity on Fedora may have unsupported-platform issues.
- Previously used Unity 6000.6.12f1, URP Forward+, Input System, CLI and AI tooling. Verify versions and package compatibility; do not upgrade blindly.
- Use Unity Personal and Blender where practical. No paid purchases, subscriptions, cloud GPU, account creation or external uploads without approval.
- Owner is creative director and final human tester. Agent handles implementation, instrumentation, repeatable technical checks and documentation. Human review is mandatory for visual quality, feel and immersion.
- No fixed four-week schedule. Work in short, independently testable increments. Report actual elapsed agent time, human review time and blockers. Do not equate fast code generation with fast asset production.

## 3. Research questions and success definition
| ID | Question | Evidence required |
|---|---|---|
| R1 | Can agents produce usable 3D assets? | Repeatable source-to-prefab pipeline, visual review and measured production effort |
| R2 | Can we build convincing complex scenes? | Exterior, interior, vegetation, lighting, materials and varied props in a playable build |
| R3 | Can we integrate believable characters? | Rigged player and NPCs, locomotion, interactions, facial animation and retargeting |
| R4 | Can a living world scale? | NPC schedules, navigation, simulation LOD, persistence and measured scaling |
| R5 | Can we produce cinematics? | In-engine dialogue sequence with camera, audio, animation and return to gameplay |
| R6 | Can all systems coexist efficiently? | Combined standalone benchmark and streaming soak test |
| R7 | Can the workflow scale economically? | Asset provenance, time/cost ledger, failure rates and reproducibility |

Each question receives PASS, PARTIAL, FAIL or NOT TESTED, with evidence and limitations. A visually attractive screenshot alone is not a pass. An imported asset proves integration, not original asset production.

## 4. Scope and representative test world
Use a fictional, contemporary or historical-neutral test district; the final Game 1 setting is deliberately undecided. Begin with one furnished two-storey house, then one street, then a district. Suggested final stress envelope: 1 km², 50 buildings, 10 accessible interiors, 100 persistent NPC records, 50 fully active NPCs, 2,000 props and 5,000 vegetation instances. These are provisional scaling points, not mandatory content counts or performance guarantees. Use a fixed seed and reproducible placement. Include outdoor daylight, dense street, indoor room, vegetation/water and night/weather scenarios. Include a small multi-level building and narrow passages to exercise navigation and occlusion. Distinguish unique assets from repeated instances.

Out of scope: commercial release, polished storyline, full combat, economy, multiplayer, vehicles as a full gameplay system, giant map, custom engine, voxel terrain, extensive inventory, monetization. Simple test interactions and a branching dialogue are allowed solely to validate integration. No real brands or identifiable real people needed.

## 5. Tool strategy and asset pipeline
Blender is the preferred source for complex geometry, UVs, rigs, animations, LOD meshes and baked textures. Unity is the preferred environment for terrain, prefab assembly, lighting, navigation, physics, real-time effects, gameplay and cinematics. Unity primitives or procedural meshes are acceptable for blockouts and simple assets. Compare a representative building produced with Blender automation against Unity modular assembly; record quality, authoring time, iteration speed, geometry, memory and maintainability. Do not force a single tool for every asset.

Pipeline: asset specification -> source creation/acquisition -> validation -> explicit export (FBX or other verified format) -> Unity import -> prefab generation -> scene assembly -> technical checks -> human review. Keep editable source files and scripts separate from generated runtime assets. Prefer explicit exports rather than relying on implicit .blend import. Verify coordinate axes, units (1 Unity unit = 1 metre), pivot, scale, normals, UVs, material slots, texture color space, rig mapping, collider suitability and LOD transitions. Use stable IDs and deterministic generation where feasible. Re-running generators must not duplicate assets or overwrite hand edits without explicit policy.

Evaluate three acquisition routes: existing licensed assets; procedural Blender/Unity assets; generative AI assets if approved and available. For each, record visual quality, consistency, time, cost, polygon count, texture footprint, rig quality, editability and commercial rights. Use existing rigged characters and animation libraries as controls, not as proof of original character generation. Verify licenses individually, including redistribution restrictions, attribution and generated content terms. Never assume free means commercially reusable. Maintain asset manifest with source URL, author, license, acquisition date, modifications, source path and runtime path. No unlicensed assets in distributable builds.

Suggested automation: Blender background Python scripts; Unity C# Editor scripts and batchmode where supported. Rendering-dependent tests must use a graphics-capable session, not a no-graphics build. Verify tool availability and use timeouts, logs and explicit exit codes. Do not assume the agent can see the editor or play the game; provide screenshots, logs and human review builds.

## 6. Functional requirements and acceptance experiments
### E0 — Foundation
Create isolated Git repository/project, verify toolchain, configure URP, input, build targets, test framework, logging and reproducible scene generation. Establish empty-scene baseline. Produce a standalone Linux build and verify launch. Windows build is optional if modules are available. Acceptance: clean checkout can reproduce baseline using documented steps.

### E1 — Asset pipeline and furnished house
Produce modular walls, floors, roofs, doors, windows, stairs, furniture and materials; include at least one original procedural asset and one licensed reference asset. Test texture maps (albedo, normal, roughness/metallic), UVs, LODs, collisions and prefab reuse. Build a furnished two-storey house with enterable rooms and working door. Test import/export round trip and regeneration. Acceptance: no missing materials, obvious scale errors, broken collisions or invalid references; owner approves visual quality. Record asset creation and revision time.

### E2 — Complex environment
Assemble a street and expand to district using modular assets. Include terrain, roads, buildings, interiors, foliage, water, signage, decals, varied props and lighting. Test occlusion, batching/instancing, LODs and texture streaming. Include unique and repeated meshes. Acceptance: coherent scene, navigable geometry, no obvious popping or major visual defects at normal play distance; report counts and performance at each density.

### E3 — Player, characters and animation
Implement third-person camera and controller with walk/run/sprint, jump, crouch, stairs, interaction and camera collision. Import at least two visually distinct rigged humanoids, retarget shared animation clips, configure blend trees, IK where useful, sitting and door interaction. Test facial blend shapes or equivalent, simple lip sync and clothing. Acceptance: owner approves movement, transitions, camera and character appearance; technical checks detect missing rigs/clips and invalid state transitions. Document which assets were authored versus acquired.

### E4 — NPC simulation
Implement data-driven NPC identities, schedules, destinations, navigation, obstacle avoidance, simple interaction and persistent state. Separate logical simulation from rendered agents. Test 10/25/50/100 active NPCs and optionally 200 if safe. Use simulation LOD, bounded pathfinding work and animation culling as justified. Acceptance: NPCs navigate representative interiors and streets, recover from blocked paths, persist across unload/reload and do not produce unbounded work or memory growth. Record active versus logical NPC counts.

### E5 — Visual effects, sprites, UI and audio
Test day/night, shadows, rain/fog, particles, wind, reflections and post-processing. Include transparent sprites, billboard effects, world-space icons, decals and basic HUD/dialogue UI; test alpha sorting, overdraw, texture atlases and readability. Include spatial audio, footsteps, ambience and dialogue playback. Acceptance: owner approves atmosphere and readability; isolate cost of each effect and document quality tiers. Avoid requiring HDRP-only features in URP; choose compatible alternatives.

### E6 — Cinematic and narrative integration
Create a 60–90 second in-engine sequence with two characters, dialogue, camera transitions, facial/body animation, audio and one choice with two observable outcomes. Use Timeline/Cinemachine or justified alternatives. Test entry, skip, interruption, replay, state persistence and return of player control. Acceptance: no broken camera/input state, missing audio or obvious synchronization defects; owner judges cinematic quality. No full narrative engine required.

### E7 — Streaming and persistence
Partition district into independently loadable regions; compare additive scenes/Addressables or another justified mechanism. Load asynchronously, bound concurrent work, release assets and maintain persistent IDs. Test repeated travel, interior transitions, save/load and teleport stress. Acceptance: no lost state, duplicate NPCs, missing references or sustained memory growth after warm-up. Record load latency and frame spikes. Do not add complex streaming if measured scale does not justify it; document alternative and limitations.

### E8 — Combined validation
Integrate all representative workloads. Run fixed traversal, dense crowd, indoor/outdoor transition, night/rain and cinematic scenarios. Run a 60-minute exploration/streaming soak, then repeat baseline. Owner performs final hands-on review. Deliver feasibility verdict, recommended Game 1 scope, reusable systems, unresolved risks and evidence. Do not begin Game 1 production automatically.

## 7. Architecture and engineering requirements
Prefer modular components and data-driven configuration over speculative framework building. Suggested boundaries: Core/Bootstrap, World/Streaming, Assets/Import, Player/Camera, Characters/Animation, NPC/Simulation, Interaction, Cinematics, Audio/UI, Benchmarking and Editor/Generators. Separate runtime from editor-only code. Use ScriptableObjects or serializable configuration for tunable parameters. Keep persistent world state separate from scene objects. Define stable IDs, save schema version, event contracts and ownership of resources. Avoid per-frame polling, unbounded queues and allocations in hot paths; profile before introducing Jobs/Burst/ECS. No requirement to use ECS. Document alternatives and decisions in ADRs. Preserve visual quality when optimizing or explicitly report tradeoffs.

## 8. Benchmark protocol and provisional budgets
Use standalone builds at fixed 1920×1080, recorded render scale, quality preset, graphics API, driver, power mode, seed and camera route. Record VSync/FPS cap/upscaling settings. Compare capped 60 FPS for headroom and uncapped for throughput; do not interpret GPU utilization alone as a bottleneck. Warm up, then run at least three comparable trials (suggested 120 seconds each). Report median and worst trial, average FPS, 1% low (define calculation), p95/p99 frame times, CPU/GPU timings where supported, peak/steady RAM and VRAM, GC allocations, draw calls, triangles, active entities and streaming latency. Mark unsupported counters unavailable; do not fabricate them. Capture Unity Profiler/ProfilerRecorder, Memory Profiler, Frame Debugger and NVIDIA telemetry as applicable. Separate process RSS from total system memory and dedicated VRAM from shared memory. Record editor overhead separately. Save raw CSV/JSON, build commit, settings and summary. Use identical scenarios for regressions.

| Metric | Initial target | Investigation trigger |
|---|---|---|
| Average FPS | >=60 at 1080p | <60 |
| 1% low FPS | >=45 | <30 |
| p95 frame time | <=22.2 ms | >33.3 ms |
| Dedicated VRAM | <=5 GB | >5.5 GB or paging |
| Game process RAM | <=8 GB | >8 GB or system swapping |
| Streaming | No disruptive stalls | Repeated >50 ms frame spikes |
| Soak | 60 min, bounded memory | Crash, sustained growth or state loss |
| Regression | No unexplained >10% slowdown | Investigate against comparable baseline |

Targets are hypotheses, not promises. CPU/GPU timing can overlap. If a target fails, isolate bottleneck, optimize, retest, or recommend a revised scope with explicit owner approval. Include thermal throttling and background workloads in interpretation.

## 9. Developer controls
Provide a simple in-game debug panel or CLI/config-driven equivalent: scenario/seed, NPC count, prop/building/vegetation density, texture quality, shadows, weather, AI, physics, streaming and cinematic toggles. Show measured FPS, frame times, memory and scene counts where supported. Export benchmark configuration and results. Allow safe reset and cap resource-heavy settings; no need for polished UI. Include fixed camera route and optional automated traversal. Do not present synthetic estimates as live telemetry.

## 10. Testing and human approval workflow
Automate compilation, EditMode/PlayMode tests, import checks, missing references, collider/rig validation, scene loading, save round-trip, deterministic generation, resource lifecycle and repeatable benchmarks where feasible. Automated tests do not replace human playtesting. For every milestone, provide a runnable build, concise changes, exact launch instructions, expected behaviour, known issues, benchmark summary and a 5–10 minute human checklist. Owner checks visual quality, artistic consistency, camera comfort, movement feel, animation naturalness, audio, immersion and obvious glitches. Record ACCEPT / REVISE / DEFER with notes. Stop at agreed review gates; do not silently treat a passing automated test as creative approval. Bundle related changes to minimize manual testing interruptions.

## 11. Repository and deliverables
Suggested layout (adapt to inspected tooling): Assets/Game15/{Runtime,Editor,Tests,Scenes,Prefabs,Art}; ArtSource/{Blender,Scripts,References}; Tools/{Benchmarks,Validation}; docs/; benchmarks/; Builds/ (ignored). Track Unity .meta files and project/package settings; ignore Library, Temp, Logs, generated builds and secrets. Use Git LFS for large binary source assets if available and appropriate; verify storage constraints. Keep generated artifacts reproducible; never commit credentials. Use milestone feature branches, small commits, reviewable diffs and tagged benchmark baselines. Do not push remotely without authorization.

Required documents: docs/PLAN.md (dependencies, milestones, acceptance gates, estimates); docs/ARCHITECTURE.md; docs/EXPERIMENT_LOG.md (hypothesis, method, result, decision); docs/ASSET_PIPELINE.md; docs/ASSET_MANIFEST.csv; docs/BENCHMARK_PROTOCOL.md; docs/TEST_REPORT.md; docs/DECISIONS.md; docs/RISKS.md; docs/FEASIBILITY_REPORT.md; README.md with setup/build/run instructions. Keep a machine-readable benchmark ledger and asset generation scripts. Document failed approaches as well as successful ones.

## 12. Risk register and decision rules
- Asset quality/consistency: compare generated and reference assets early; use owner review and a small style guide.
- Animation/rig complexity: start with known-good rigs, then test original production separately.
- Fedora/tool compatibility: verify actual editor, GPU and build support before architecture commitments.
- Memory/performance: use bounded density sweeps, profile combined workloads and avoid premature optimization.
- Licensing: quarantine assets with unclear rights; no unauthorized scraping or paid downloads.
- Scope creep: every feature must map to a research question; defer game-specific mechanics.
- Human review bottleneck: batch checkpoints and automate objective checks, not subjective approval.
- AI-generated code quality: inspect diffs, test failure cases, avoid unnecessary dependencies and document tradeoffs.

## 13. First response required from Claude Code
Before implementing, return: (1) environment/repository audit with verified facts and unknowns; (2) proposed architecture and Blender/Unity split; (3) milestone plan with dependencies, acceptance tests and review gates; (4) asset sourcing and automation strategy; (5) benchmark protocol and baseline plan; (6) estimated agent effort and human review effort separately; (7) risks, decisions requiring owner input and any blockers; (8) proposed branch and file layout. Ask only questions that materially block progress. Prefer reversible defaults and record assumptions. After approval, execute E0 and E1 first, then present evidence for review. Later milestones may be reordered or parallelized if dependencies and test integrity are preserved.

## 14. Exit decision
The final report must distinguish technical, performance, production and commercial feasibility. For each research question, link evidence and classify status. Recommend GO, CONDITIONAL GO or NO GO for Game 1, with a proposed visual style, world density, NPC budget, asset pipeline, reusable modules, estimated content production throughput and remaining uncertainties. A failed experiment is a valid research result. The goal is reliable knowledge, not a predetermined positive verdict.
