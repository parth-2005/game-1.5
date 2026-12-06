#!/usr/bin/env python3
"""E1.2 WS0/WS1 matrix runner. Resumable: one CSV row per run in benchmarks/E12_<set>.csv; existing keys are skipped.
Usage: ws.py ws0 | ws1 | ws1rep   (see CONFIGS). Each run: Stress scene, 5 s warm-up + 15 s recording, 1 trial (diagnostic; repeat on throttling after cooldown)."""
import csv, importlib.util, itertools, pathlib, sys, types, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("bench", ROOT / "Tools/Benchmarks/bench.py"); bench = importlib.util.module_from_spec(spec); spec.loader.exec_module(bench)
COLS = ["set","key","rep","n","route","mode","toggles","avgFps","p95Ms","p99Ms","low1pct_fps","worst1pct_fps","maxMs","spikes50","cpuMainMs","cpuRenderMs","gpuMs","drawCalls","batches","setPass","shadowCasters","triangles","rss_mb","vram_delta_mb","gpu_temp_max","gpu_power_w","cpu_temp_end","retries","invalid"]
def configs(which):
    if which == "ws0":   # draw-call / cost attribution on one furnished building (exterior view + interior traversal)
        tog = {"default": [], "shadowlights_off": ["-g15-shadowlights","0"], "lights_off": ["-g15-lightsoff","1"], "mainshadow_off": ["-g15-mainshadow","0"],
               "cascades1": ["-g15-cascades","1"], "cascades2": ["-g15-cascades","2"], "msaa1": ["-g15-msaa","1"], "msaa2": ["-g15-msaa","2"], "srp_batcher_off": ["-g15-srpb","0"],
               "cheap_combo": ["-g15-shadowlights","0","-g15-cascades","2"]}
        out = [("EMPTY", dict(rep="F", n=0, route="vis", extra=[], mode=(0,0)))]
        for route in ("vis", "enter"):
            for k, v in tog.items(): out.append((f"F1_{route}_{k}", dict(rep="F", n=1, route=route, extra=v, mode=(0,0))))
        return out
    out = []
    ns = [1, 10, 25, 50, 100]
    if which == "ws2":   # kit v2 buildings (Stress2 scene), 60 FPS cap only: M all-active, J merged+inactive interiors, E exterior-only
        for rep in "MJE":
            for n in (10, 50, 100):
                for route in ("vis", "street") + (("enter",) if rep in "MJ" else ()): out.append((f"V{rep}{n}_{route}_cap60", dict(rep=rep, n=n, route=route, extra=[], mode=(60, 0), scene="Stress2")))
        return out
    if which == "ws5":   # lighting-element cost at a realistic load (50 v2 buildings, street route, merged shell + inactive interiors), 60 FPS cap only
        tog = {"basic": [], "trilight": ["-g15-trilight", "1"], "grade": ["-g15-grade", "1"], "improved_no_ssao": ["-g15-trilight", "1", "-g15-grade", "1"]}   # SSAO excluded: renderer feature added programmatically broke player rendering (NullReference); see log
        for route in ("street", "enter"):
            for k, v in tog.items(): out.append((f"L50_{route}_{k}", dict(rep="J", n=50, route=route, extra=v, mode=(60, 0), scene="Stress2")))
        return out
    if which == "ws1j":   # merged shell + inactive interiors (proximity activation): the candidate open-world representation
        for n in (10, 50, 100):
            for route in ("vis", "street", "enter"):
                out.append((f"J{n}_{route}_cap60", dict(rep="J", n=n, route=route, extra=[], mode=(60,0))))   # owner direction: 60 FPS only
        return out
    if which not in ("ws1", "ws0", "ws1rep", "ws2", "ws5"): raise SystemExit("unknown set " + which)
    if which == "ws1rep":   # representative 24/30 FPS cap checks
        for rep, n, route in [("F",25,"street"),("I",25,"street"),("E",100,"vis"),("I",100,"vis")]:
            for m in [(24,0),(30,0)]: out.append((f"{rep}{n}_{route}_cap{m[0]}", dict(rep=rep, n=n, route=route, extra=[], mode=m)))
        return out
    for rep in "FMIE":
        for n in ns:
            for route in ("vis", "street"):
                for m in [(0,0),(60,0)]: out.append((f"{rep}{n}_{route}_{'unc' if m[0]==0 else 'cap60'}", dict(rep=rep, n=n, route=route, extra=[], mode=m)))
            if rep in "FI" and n in (10, 50, 100):
                for m in [(0,0),(60,0)]: out.append((f"{rep}{n}_enter_{'unc' if m[0]==0 else 'cap60'}", dict(rep=rep, n=n, route="enter", extra=[], mode=m)))
    return out
def main():
    which = sys.argv[1]; path = ROOT / f"benchmarks/E12_{which}.csv"; done = set()
    if path.exists(): done = {r["key"] for r in csv.DictReader(open(path))}
    else: path.parent.mkdir(exist_ok=True); csv.writer(open(path, "w", newline="")).writerow(COLS)
    todo = [(k, c) for k, c in configs(which) if k not in done]; print(len(todo), "runs to do", flush=True); t0 = time.time()
    for i, (key, c) in enumerate(todo):
        a = types.SimpleNamespace(build="Builds/Linux/Game15.x86_64", scene=c.get("scene", "Stress"), scenario=f"{which}_{key}", seed=1, warmup=5, duration=15,
                                  extra=["-g15-rep", c["rep"], "-g15-n", str(c["n"]), "-g15-route", c["route"], *c["extra"]])
        fps, vs = c["mode"]; outdir = ROOT / "benchmarks/raw" / f"E12_{which}" / key; outdir.mkdir(parents=True, exist_ok=True)
        try: r = bench.run_valid(a, fps, vs, 0, outdir)
        except Exception as e: print("RUN FAILED", key, e, flush=True); continue
        f = r["frame"]; g = lambda k: r.get(k, "unavailable")
        row = [which, key, c["rep"], c["n"], c["route"], "uncapped" if fps == 0 else f"cap{fps}", r.get("toggles", ""), f"{f['avgFps']:.1f}", f"{f['p95Ms']:.2f}", f"{f['p99Ms']:.2f}", f"{f['onePercentLowFps']:.1f}", f"{f['worst1PctMeanFps']:.1f}", f"{f['maxMs']:.1f}", f["spikesOver50Ms"],
               g("cpuMainThreadMs"), g("cpuRenderThreadMs"), g("gpuTimeMs"), g("drawCalls"), g("batches"), g("setPassCalls"), g("shadowCasters"), g("triangles"), f"{r['rss_mb_peak']:.0f}", f"{r['vram_peak_delta_mb']:.0f}", r["gpu_temp_c_max"], f"{r['gpu_power_w_mean']:.0f}", r.get("cpu_temp_c_max_at_end"), r["retries"], r["invalid_after_retries"]]
        csv.writer(open(path, "a", newline="")).writerow(row)
        print(f"[{i+1}/{len(todo)}] {key}: {f['avgFps']:.0f} fps p99 {f['p99Ms']:.1f} ms draw {g('drawCalls')} gpu {g('gpuTimeMs')} retries {r['retries']} ({(time.time()-t0)/60:.1f} min)", flush=True)
main()
