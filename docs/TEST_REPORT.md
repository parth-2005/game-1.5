# Test report
Run: `Tools/run_tests.sh all` (licensing gate → EditMode → PlayMode). Results: `Logs/test_*.xml` (local). Status at E1: **23/23 passing, licence gate 0 violations**.

## EditMode (16)
FrameStats percentile/1%-low/worst-1% definitions; Pcg32 determinism + keyed streams; CommandLine parsing; **scene regeneration is semantically identical**; prefab IDs match file names and are unique; no missing/default materials (all `g15_*`, URP Lit); no missing scripts / broken nested prefabs; meshes have UV0 + normals + sane bounds; **real-world scale** (wall 2.8×2.0×0.2 m, slab 0.2 m, stair riser 0.15–0.20 m / tread, door 2.05 m, chair/table/bed dimensions, axis-mapping probe); colliders present; LOD groups (3 levels, LOD2 < 50% tris); texture colour space/type (normal map, linear masks); materials have textures; layout references only existing prefabs, ≥ 8 doors.
## PlayMode (7)
Baseline scene loads with harness. For **each assembly route** (modular, Blender shell): closed door blocks / open door passes; every doorway passable on the navmesh in both directions; every room on both floors reachable by navmesh path **and physically walked** with a `CharacterController` from outside (incl. stairs).
## Scripted checks (not NUnit)
`Tools/Validation/check_licenses.py` (licensing gate), `Tools/variation_test.sh` (12 seeded houses: rooms/doorways reachable, no skipped required furniture), `Tools/regen_e1.sh` (idempotent regeneration, timings).
## Known gaps
No automated visual-regression comparison yet (captures are inspected by the agent and the owner); texture-streaming and memory-growth tests start in E2/E7; IL2CPP builds untested.
