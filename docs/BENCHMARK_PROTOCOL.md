# Benchmark Protocol
Standalone Linux Vulkan build, 1920x1080, fixed seed and camera route. Record: quality preset, render scale, VSync/FPS cap, upscaling, GPU name, driver, power/thermal state, commit.
Warm-up, then >=3 trials (120 s suggested; E1 used 30 s, to be lengthened for E8). Report median and worst trial.
**Frame-rate targets (owner direction): 24, 30 and 60 FPS. No uncapped runs; quality (graphics + physics) takes priority over throughput.**
Modes (`bench.py --modes FPS:vsync,...`, default `24:0,30:0,60:0,60:1`): `N:0` = software cap (`Application.targetFrameRate`, vsync off); `N:v>0` = display-synced (the panel is 60 Hz, so 60:1 and 30:2 are valid; **24 is not a divisor of 60** so it is only benchmarked with a software cap).
Each run reports the frame budget (1000/FPS ms) and `pct_frames_within_budget` (share of frames finishing within budget +10%), in addition to the statistics below.

## Definitions (frame times in ms, from per-frame samples after warm-up)
- **Average FPS** = frames / total time.
- **p95 / p99 frame time** = 95th / 99th percentile of frame time (nearest-rank).
- **1% low FPS** = 1000 / p99 frame time.
- **Worst-1% mean FPS** = 1000 / mean frame time of the slowest 1% of frames. Reported separately from 1% low.
- Spikes: count of frames > 50 ms.

## Memory / GPU
Process RSS and PSS reported separately from system memory. Dedicated VRAM via `nvidia-smi` at 1 Hz (not shared). GPU clocks and throttle reasons logged. Unsupported counters are written as `unavailable`, never estimated.

## Output
CSV per-frame + JSON summary + settings snapshot in `benchmarks/` (summaries tracked; raw traces ignored). Baselines tagged `bench/<id>`.

## Owner direction, 2026-12-06 (applies to all new measurements)
**New benchmark runs use the 60 FPS software cap only** (no uncapped runs, no 24/30 FPS runs). Rationale: the game targets 60 FPS with quality prioritised over throughput, so the question is "does it hold 60 FPS with budget to spare", judged by p99 frame time, 1% low and share of frames within budget, plus separate main/render/GPU thread times. Data already collected (E0/E1.1 runs; E1.2 WS0 and WS1 including uncapped diagnostics) is kept unchanged as part of the record, and its uncapped figures remain flagged as noisy where throttling was detected. `Tools/Benchmarks/ws.py` still contains the older uncapped/24/30 configurations for reproducibility, but new sets are defined at 60 only.
