# Benchmark Protocol
Standalone Linux Vulkan build, 1920x1080, fixed seed and camera route. Record: quality preset, render scale, VSync/FPS cap, upscaling, GPU name, driver, power/thermal state, commit.
Warm-up, then >=3 trials (suggested 120 s). Report median and worst trial. Run capped 60 FPS and uncapped.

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
