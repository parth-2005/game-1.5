#!/usr/bin/env python3
"""Benchmark orchestrator: runs N trials of the standalone build, samples nvidia-smi at 1 Hz, writes a ledger entry.

Usage: Tools/Benchmarks/bench.py --id E0-baseline [--build Builds/Linux/Game15.x86_64] [--trials 3]
         [--duration 120] [--warmup 10] [--scenario baseline_empty] [--seed 1] [--fps 0,60] [--vsync 0]
Outputs benchmarks/raw/<id>/... (ignored) and appends benchmarks/ledger.jsonl + benchmarks/<id>.summary.json (tracked).
VRAM is whole-GPU used memory minus an idle baseline taken just before launch (nvidia-smi cannot attribute graphics VRAM per process).
"""
import argparse, json, os, statistics, subprocess, sys, time, threading, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
SMI = "timestamp,memory.used,utilization.gpu,clocks.sm,clocks.mem,temperature.gpu,power.draw,clocks_throttle_reasons.active"

def smi_once():
    out = subprocess.run(["nvidia-smi", f"--query-gpu={SMI}", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip()
    return [x.strip() for x in out.split(",")]

def read(path, default="unavailable"):
    try: return pathlib.Path(path).read_text().strip()
    except Exception: return default

def env_info():
    smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    ac = [read(p) for p in pathlib.Path("/sys/class/power_supply").glob("A*/online")] or ["unavailable"]
    return {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "gpu": smi, "kernel": os.uname().release,
        "ac_online": ac, "platform_profile": read("/sys/firmware/acpi/platform_profile"),
        "cpu_governor": read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
        "mem_available_mb": int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) // 1024,
        "commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "dirty": bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()),
    }

def sample_smi(stop, rows):
    while not stop.is_set():
        try: rows.append([time.time()] + smi_once())
        except Exception: pass
        stop.wait(1.0)

def cpu_temp():
    t = []
    for z in pathlib.Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try: t.append(int(z.read_text()) / 1000.0)
        except Exception: pass
    return max(t) if t else None

def wait_cool(limit_c=58.0, max_s=240):
    """Cooldown between invalid/hot trials: wait until the GPU is <= limit_c (or timeout). Returns seconds waited."""
    t0 = time.time()
    while time.time() - t0 < max_s:
        try:
            if float(smi_once()[6]) <= limit_c: break
        except Exception: break
        time.sleep(5)
    return time.time() - t0

def run_trial(a, fps, vsync, trial, outdir):
    exe = str((ROOT / a.build).resolve())
    shot = str(outdir / f"trial{trial}" / "final.png")
    cmd = [exe, "-g15-bench", *(["-g15-scene", a.scene] if a.scene else []), "-g15-scenario", a.scenario, "-g15-seed", str(a.seed), "-g15-trial", str(trial),
           "-g15-warmup", str(a.warmup), "-g15-duration", str(a.duration), "-g15-fps", str(fps if vsync == 0 else 0), "-g15-vsync", str(vsync), "-g15-budget", str(fps),
           *getattr(a, "extra", []), "-g15-out", str(outdir), "-g15-screenshot", shot, "-logFile", str(outdir / f"trial{trial}.player.log")]
    idle = smi_once(); idle_used = float(idle[1])
    rows, stop = [], threading.Event()
    th = threading.Thread(target=sample_smi, args=(stop, rows)); th.start()
    t0 = time.time()
    p = subprocess.run(cmd, cwd=str(pathlib.Path(exe).parent), timeout=a.warmup + a.duration + 120)
    stop.set(); th.join()
    summ = json.loads((outdir / f"trial{trial}" / "summary.json").read_text())
    used = [float(r[2]) for r in rows if len(r) > 2]
    (outdir / f"trial{trial}" / "smi.csv").write_text(SMI + "\n" + "\n".join(",".join(map(str, r)) for r in rows))
    throttle = sorted({r[8] for r in rows if len(r) > 8})
    summ["exit_code"] = p.returncode
    summ["vram_idle_baseline_mb"] = idle_used
    summ["vram_peak_total_mb"] = max(used) if used else "unavailable"
    summ["vram_peak_delta_mb"] = (max(used) - idle_used) if used else "unavailable"
    summ["gpu_util_pct_mean"] = statistics.mean(float(r[3]) for r in rows) if rows else "unavailable"
    summ["gpu_temp_c_max"] = max(float(r[6]) for r in rows) if rows else "unavailable"
    summ["gpu_power_w_mean"] = statistics.mean(float(r[7]) for r in rows if r[7] not in ("[N/A]", "")) if rows else "unavailable"
    summ["throttle_reason_codes_seen"] = throttle
    bad = 0x4 | 0x8 | 0x20 | 0x40 | 0x80  # SW power cap, HW slowdown, SW thermal, HW thermal, HW power brake
    summ["cpu_temp_c_max_at_end"] = cpu_temp()
    summ["throttle_concerning"] = any(int(c, 16) & bad for c in throttle if c.startswith("0x"))
    series = (outdir / f"trial{trial}" / "series.csv").read_text().strip().splitlines()[1:]
    rss = [float(l.split(",")[1]) for l in series]
    summ["rss_mb_first"], summ["rss_mb_last"], summ["rss_mb_peak"] = rss[0], rss[-1], max(rss)
    summ["wall_s"] = time.time() - t0
    (outdir / f"trial{trial}" / "summary.json").write_text(json.dumps(summ, indent=2))
    return summ

def run_valid(a, fps, vsync, trial, outdir, retries=2):
    """Run a trial; if throttling (power/thermal) was flagged, cool down and repeat up to `retries` times. The final summary records retries and whether it stayed throttled."""
    waited = 0; r = None
    for attempt in range(retries + 1):
        r = run_trial(a, fps, vsync, trial, outdir)
        if not r.get("throttle_concerning") or attempt == retries: break
        waited += wait_cool()
    r["retries"] = attempt; r["cooldown_waited_s"] = round(waited, 1); r["invalid_after_retries"] = bool(r.get("throttle_concerning"))
    (outdir / f"trial{trial}" / "summary.json").write_text(json.dumps(r, indent=2)); return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True); ap.add_argument("--build", default="Builds/Linux/Game15.x86_64")
    ap.add_argument("--trials", type=int, default=3); ap.add_argument("--duration", type=float, default=120)
    ap.add_argument("--warmup", type=float, default=10); ap.add_argument("--scenario", default="baseline_empty")
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--scene", default=""); ap.add_argument("--modes", default="24:0,30:0,60:0,60:1", help="comma list of FPS:vsyncCount. vsync 0 = software cap at FPS; vsync N>0 = display-synced (FPS is the budget, e.g. 60:1 on a 60 Hz panel, 30:2)")
    a = ap.parse_args()
    env = env_info()
    result = {"id": a.id, "args": vars(a), "env": env, "runs": {}}
    for mode in a.modes.split(","):
        fps, vsync = (int(x) for x in mode.split(":")); label = f"cap{fps}" if vsync == 0 else f"vsync{vsync}_{fps}fps"
        outdir = ROOT / "benchmarks" / "raw" / a.id / label; outdir.mkdir(parents=True, exist_ok=True)
        trials = [run_trial(a, fps, vsync, t, outdir) for t in range(a.trials)]
        key = lambda s: s["frame"]["avgFps"]
        med = sorted(trials, key=key)[len(trials) // 2]; worst = min(trials, key=key)
        pick = lambda s: {k: s["frame"][k] for k in ("avgFps", "p95Ms", "p99Ms", "onePercentLowFps", "worst1PctMeanFps", "spikesOver50Ms", "maxMs")}
        result["runs"][label] = {"budget_fps": fps, "vsync": vsync, "pct_frames_within_budget_median": med["pctFramesWithinBudget"], "pct_frames_within_budget_worst": min(t["pctFramesWithinBudget"] for t in trials),
            "gpu": med["gpu"], "graphicsApi": med["graphicsApi"], "median_trial": pick(med), "worst_trial": pick(worst),
            "cpuTimeMs": med["cpuTimeMs"], "gpuTimeMs": med["gpuTimeMs"], "drawCalls": med["drawCalls"], "triangles": med["triangles"],
            "gcAllocPerFrameBytes": med["gcAllocPerFrameBytes"], "rss_mb_peak": max(t["rss_mb_peak"] for t in trials),
            "vram_peak_delta_mb": max(t["vram_peak_delta_mb"] for t in trials), "throttle_reason_codes_seen": sorted({c for t in trials for c in t["throttle_reason_codes_seen"]}),
            "throttle_concerning": any(t["throttle_concerning"] for t in trials),
            "trials": len(trials), "exit_codes": [t["exit_code"] for t in trials],
        }
    (ROOT / "benchmarks").mkdir(exist_ok=True)
    (ROOT / "benchmarks" / f"{a.id}.summary.json").write_text(json.dumps(result, indent=2))
    with open(ROOT / "benchmarks" / "ledger.jsonl", "a") as f: f.write(json.dumps(result) + "\n")
    print(json.dumps(result["runs"], indent=2))
    return 0 if all(c == 0 for r in result["runs"].values() for c in r["exit_codes"]) else 1

if __name__ == "__main__": sys.exit(main())
