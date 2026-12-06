# Game 1.5 — Open World Feasibility Lab
Research project (not a game). See `GAME_1_5_SPEC.md` (requirements) and `docs/PLAN.md` (approved plan).
Status and results: `docs/EXPERIMENT_LOG.md`.

## Layout
`Assets/Game15/{Runtime,Editor,Tests,Scenes,Prefabs,Art,Generated,Authored}` · `ArtSource/{Blender,Scripts,References}` · `Tools/{Benchmarks,Validation}` · `docs/` · `benchmarks/` · `Builds/` (ignored)

## Setup / build / run (Fedora, verified in E0)
Requirements: Unity 6000.6.12f1 (`~/Unity/Hub/Editor`, Personal licence, Hub signed in), Blender 5.3, git + git-lfs, NVIDIA Vulkan driver, Python 3.
Close other Unity Editors / heavy apps first (16 GB RAM; benchmarks need an idle machine).

```bash
git clone <repo> game_1.5 && cd game_1.5 && git lfs pull
Tools/run_tests.sh all                      # EditMode + PlayMode, results in Logs/test_*.xml
Tools/build_linux.sh release                # -> Builds/Linux/Game15.x86_64  (Mono, Vulkan, 1080p windowed)
Builds/Linux/Game15.x86_64                  # interactive; F1 toggles the debug panel
Tools/Benchmarks/bench.py --id my-run       # 3x120 s, capped 60 and uncapped; see docs/BENCHMARK_PROTOCOL.md
```
Player CLI flags: `-g15-bench -g15-scenario S -g15-seed N -g15-warmup s -g15-duration s -g15-fps N -g15-vsync N -g15-out DIR -g15-screenshot FILE [-g15-panel]`.
`UNITY_BIN` overrides the editor path. Logs go to `Logs/`.
