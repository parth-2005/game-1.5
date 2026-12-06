# Experiment Log

Entry format: **Hypothesis → Method → Result → Decision**, plus agent time, human review time, blockers. Failures are logged too. Research questions R1–R7 per `GAME_1_5_SPEC.md` §3.

## Research question status

| ID | Question | Status | Evidence |
|---|---|---|---|
| R1 | Usable 3D assets from agents? | NOT TESTED | — |
| R2 | Convincing complex scenes? | NOT TESTED | — |
| R3 | Believable characters? | NOT TESTED | — |
| R4 | Living world scales? | NOT TESTED | — |
| R5 | Cinematics? | NOT TESTED | — |
| R6 | Systems coexist efficiently? | NOT TESTED | — |
| R7 | Workflow scales economically? | NOT TESTED | — |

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
