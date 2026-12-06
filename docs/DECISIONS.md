# Decisions (ADRs)
Format: context → decision → consequences. Status: accepted unless noted.

## ADR-001 Unity project at repo root; URP Forward+; Input System
Template "3D (URP)" scaffolded by `unity projects create --bare`, tutorial content removed. Assemblies: `Game15.Core`, `.Benchmark`, `.Interaction` (runtime), `.Editor` (editor-only), `.Tests.EditMode/PlayMode`. Reusable layers (Core, Benchmark, Interaction) never reference scenes or experiment content. Mono scripting backend until the IL2CPP module is installed (before E8).

## ADR-002 Benchmark definitions
Average FPS = frames/time; p95/p99 = nearest-rank percentiles of frame time; **1% low FPS = 1000/p99**; **worst-1% mean FPS = 1000 / mean frame time of the slowest 1% of frames** (reported separately). Counters unsupported by a build are written `unavailable`. FrameTimingManager samples outside 0<t<1000 ms are discarded and the valid count is reported. Uncapped runs are flagged when NVIDIA throttle bits (SW/HW power or thermal) appear.

## ADR-003 Blender→FBX→Unity axes and units
Unity's FBX importer maps exporter coordinates to `(-x, z, -y)` regardless of export axis settings (it adds a compensating root rotation). We bake a 180° Z rotation into meshes at export (`g15bl.common.export_fbx`), giving **Unity (x,y,z) = builder (x,z,y)**: +X→+X, builder +Y→Unity +Z, up→up. Exterior wall faces are −Y in the builder (−Z in Unity). 1 unit = 1 m, importer `useFileScale=true, globalScale=1`. Verified by `A-0900_orientation_probe` and `Scale_Architecture_MatchesRealWorldMetres`.

## ADR-004 Doors and navigation
- Door opening 1.1 m (1.0 m clear), leaf 1.0×2.05 m, hinge 0.5 m along the module; open angle ±100°.
- **Navmesh bakes with all doors in the open pose**; a fully open door's leaf collider is disabled so nothing snags on the leaf resting at the jamb. Closed doors are the agent's responsibility to open (`Door.Interact`).
- Agent: radius **0.3 m**, height 1.8 m, climb 0.4 m (project default agent, `ProjectSettings/NavMeshAreas.asset`). Physical capsule radius must be < agent radius (0.27 m in tests). **0.9 m clear doors are not enough**: a leaf swung against the jamb leaves a ~0.25 m walkable window, which a 0.3 m-radius agent cannot use.
- Navmesh voxel size 0.05 m, `minRegionArea` 0 (small regions otherwise vanish).
- Stepped stairs bake correctly **only when a straight run has a landing beyond its foot**; an earlier "ramp proxy" for steps was tried and discarded (it let paths enter from the side of the stair wedge).

## ADR-005 One layout source for both assembly routes
`ArtSource/Scripts/house_layout.py` emits a seeded JSON (Unity coordinates) consumed by both Unity modular assembly (route A) and Blender merged-shell assembly (route B). Guarantees like-for-like comparison and deterministic regeneration (same seed ⇒ same placements). The generator solves door positions/swing so open leaves never intersect another door's approach, then places furniture with door keep-outs and 0.7 m aisles (> agent diameter), degrading gracefully (4→2 chairs→table; optional lamps/wardrobes dropped) and recording degradations.

## ADR-006 Generated vs authored; determinism and IDs
`Assets/Game15/Generated/**` is written only by generators and never hand-edited; hand edits live in `Assets/Game15/Authored/**` (prefab variants/overrides). Generators update files in place so Unity GUIDs are stable. Determinism is **semantic** (same stats, transforms, material bindings, placements; see `SceneDeterminismTests`, layout seed tests), not byte-identical (Unity assigns random fileIDs on scene creation). Asset IDs `A-NNNN` live in the sidecar JSON, the manifest and the prefab `AssetId` component; tests assert uniqueness and file-name agreement.

## ADR-007 Licensing is a milestone gate
`Tools/Validation/check_licenses.py` runs first in `Tools/run_tests.sh`; any unlicensed/unverified/AI-generated (not yet approved) row, orphan download or undeclared texture fails the run. Allowlist: `CC0-1.0`, `project-owned`.

## ADR-008 Generative AI deferred
Per owner decision, no AI-generated assets until after G1; revisit with evidence from E1 quality.

## ADR-009 Quality-first settings, pacing and vsync (owner direction 2026-12-06)
Targets are 24, 30 and 60 FPS; we optimise physics and graphics quality, not throughput. **No uncapped benchmark runs.** Settings (applied by `ProjectConfigurator`): URP MSAA 4x, 4096 main shadow map, 4 cascades to 60 m, soft shadows (high), HDR, interior point lights cast soft shadows; physics 60 Hz fixed step with 12 position / 4 velocity solver iterations; collision meshes pre-baked, incremental GC, graphics jobs + multithreaded rendering, low managed stripping. Pacing: the panel runs 60 Hz (also offers 144 Hz), so 60 and 30 FPS can be display-synced (`vSyncCount` 1 and 2) but **24 FPS is not a divisor of 60** and would judder, so 24 uses a software cap (`Application.targetFrameRate`, vsync off). Benchmarks run software caps for 24/30/60 plus a 60 Hz vsync run, and report the share of frames within the frame budget in addition to the percentile statistics.
