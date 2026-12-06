#!/usr/bin/env python3
"""Generates docs/E1_2_WS0_WS1_RESULTS.md tables from benchmarks/E12_*.csv (reproducible). Pass criterion at the 60 FPS cap: p99 frame time <= 18.5 ms (16.7 ms budget + 10%)."""
import csv, pathlib, statistics
ROOT = pathlib.Path(__file__).resolve().parents[2]; B = ROOT / "benchmarks"
def load(n): return list(csv.DictReader(open(B / n)))
f = lambda r, k: float(str(r[k]).split(" ")[0])
ws0, ws1, ws1j = load("E12_ws0.csv"), load("E12_ws1.csv"), load("E12_ws1j.csv")
out = []; P = out.append
REP = {"F": "Furnished + active (modular prefabs)", "M": "Furnished + active (merged shell)", "I": "Inactive interiors (modular)", "J": "Merged shell + inactive interiors", "E": "Exterior-only (merged shell)"}
P("## WS0 — draw-call attribution (1 furnished modular building; uncapped diagnostic; ms values noisy where flagged)\n")
P("| Config | draw calls | shadow casters | triangles (k) | main ms | render ms | GPU ms | throttle-flagged |\n|---|---|---|---|---|---|---|---|")
for r in ws0:
    P(f"| {r['key']} | {f(r,'drawCalls'):.0f} | {f(r,'shadowCasters'):.0f} | {f(r,'triangles')/1000:.0f} | {f(r,'cpuMainMs'):.2f} | {f(r,'cpuRenderMs'):.2f} | {f(r,'gpuMs'):.2f} | {'yes' if r['invalid']=='True' else 'no'} |")
P("\n## WS1 — 60 FPS cap, all representations (p99 ms / 1% low FPS / main ms / render ms / GPU ms / draw calls / RSS MB / VRAM+ MB)\n")
rows = {}
for r in ws1 + ws1j:
    if r["mode"] == "cap60": rows[(r["rep"], int(r["n"]), r["route"])] = r
for route in ("vis", "street", "enter"):
    P(f"\n**Route `{route}`**\n\n| Representation | N | p99 ms | 1% low | main | render | GPU | draws | RSS | VRAM+ | holds 60? |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for rep in "FMIJE":
        for n in (1, 10, 25, 50, 100):
            r = rows.get((rep, n, route))
            if r: P(f"| {rep} | {n} | {f(r,'p99Ms'):.1f} | {f(r,'low1pct_fps'):.1f} | {f(r,'cpuMainMs'):.2f} | {f(r,'cpuRenderMs'):.2f} | {f(r,'gpuMs'):.2f} | {f(r,'drawCalls'):.0f} | {f(r,'rss_mb'):.0f} | {f(r,'vram_delta_mb'):.0f} | {'yes' if f(r,'p99Ms') <= 18.5 else '**NO**'} |")
P("\n**Largest N that holds 60 FPS (p99 ≤ 18.5 ms) per representation and route** (tested N: 1/10/25/50/100; J: 10/50/100; `enter` only for F, I, J):\n\n| Representation | vis | street | enter |\n|---|---|---|---|")
for rep in "FMIJE":
    cells = []
    for route in ("vis", "street", "enter"):
        ok = [n for n in (1, 10, 25, 50, 100) if (rep, n, route) in rows and f(rows[(rep, n, route)], "p99Ms") <= 18.5]
        tested = [n for n in (1, 10, 25, 50, 100) if (rep, n, route) in rows]
        cells.append("—" if not tested else (f"≥{max(ok)} (all tested)" if len(ok) == len(tested) else (f"{max(ok)}" if ok else "<tested range")))
    P(f"| {REP[rep]} | " + " | ".join(cells) + " |")
P("\n**Per-building incremental cost** (uncapped diagnostic, vis route, slope between N=10 and N=100, main-thread ms/building and RSS MB/building):\n\n| Representation | main ms/building | RSS MB/building |\n|---|---|---|")
unc = {(r["rep"], int(r["n"]), r["route"]): r for r in ws1 if r["mode"] == "uncapped"}
for rep in "FMIE":
    a, b = unc.get((rep, 10, "vis")), unc.get((rep, 100, "vis")); c10, c100 = rows.get((rep, 10, "vis")), rows.get((rep, 100, "vis"))
    if a and b and c10 and c100: P(f"| {REP[rep]} | {(f(b,'cpuMainMs')-f(a,'cpuMainMs'))/90:.3f} | {(f(c100,'rss_mb')-f(c10,'rss_mb'))/90:.1f} |")
emp = next(r for r in ws0 if r["key"] == "EMPTY")
P(f"\n**Fixed engine cost (empty scene, same URP settings):** {f(emp,'drawCalls'):.0f} draw calls, main {f(emp,'cpuMainMs'):.2f} ms, render {f(emp,'cpuRenderMs'):.2f} ms, GPU {f(emp,'gpuMs'):.2f} ms, RSS {f(emp,'rss_mb'):.0f} MB, VRAM+ {f(emp,'vram_delta_mb'):.0f} MB (1080p, MSAA 4x, 4096 shadow map).")
(ROOT / "docs/_ws_tables.md").write_text("\n".join(out)); print("wrote docs/_ws_tables.md", len(out), "lines")
