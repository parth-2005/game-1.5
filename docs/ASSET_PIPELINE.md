# Asset pipeline (E1)
```
ArtSource/materials.json ─► Tools/assets/fetch_ambientcg.py ─► ArtSource/Downloads/ambientcg/<ID>/   (CC0 sources, LFS, manifest row per set)
                           Tools/assets/pack_textures.py ─► Assets/Game15/Generated/Textures/*_{albedo,normal,ms,ao}.*  + materials.json
ArtSource/Scripts/build_kit.py (Blender, headless) ─► Generated/Models/A-xxxx_*.fbx + *.json sidecars (+ kit_report.json)
ArtSource/Scripts/house_layout.py --seed N ─► ArtSource/layouts/house_01.json
ArtSource/Scripts/build_house_blender.py ─► Generated/Models/A-0050_house_shell.fbx        (route B)
Unity: AssetPipeline.RunCli  (materials → FBX import via G15AssetPostprocessor → prefabs per sidecar)
Unity: HouseGenerator.GenerateCli / GenerateBlenderRoute (house prefab + scene + editor-baked navmesh)
Unity: PreviewRenderer.{HouseViewsCli,TurntablesCli} ─► Captures/**  (self-inspection + human review)
Tools/Validation/check_licenses.py, Tools/run_tests.sh, Tools/variation_test.sh
```
One command: `Tools/regen_e1.sh [--seed N] [--skip-capture]` (timings in `Logs/e1_timing.tsv`; full run ≈ 2 min).

## Conventions
- Units metres; Blender builders in "builder space", exported with the ADR-003 bake. Pivots: wall modules bottom-left end, thickness centred on y=0, **exterior face −Z (Unity)**; slabs corner pivot with top at y=0; props bottom-centre; door leaf at the hinge edge.
- Materials named `g15_*` (FBX material names must match `Generated/Materials/*.mat`; missing → test failure, never a silent default). UVs are in **metres** (1 UV = 1 m); `materials.json.tile_m` converts to texture repeats.
- Textures: albedo sRGB; normal = OpenGL (ambientCG `NormalGL`); `_ms` = R metallic, A smoothness (=1−roughness), linear; `_ao` linear. Max 2048, BC7-class compression, mipmaps, streaming mips.
- LODs: `<name>_LOD0..2` in one FBX → Unity creates the LODGroup (chair, lamp; ratios 1/0.5/0.2).
- Colliders: architecture = MeshCollider (LOD0); furniture/door = BoxCollider from renderer bounds.

## Regeneration policy
Generators are idempotent and update in place (GUID-stable). Never edit `Generated/`; use `Authored/` overrides. A re-run must produce semantically identical output (tests) and zero new GUIDs.

## Provenance
`docs/ASSET_MANIFEST.csv`: one row per downloaded set (URL, author, licence, licence URL, date, verification) and per procedural asset (generator, seed). `origin ∈ {downloaded, procedural, manual, ai-generated}`.
