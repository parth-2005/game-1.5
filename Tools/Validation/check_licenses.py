#!/usr/bin/env python3
"""Licensing acceptance gate (mandatory for every milestone). Fails (exit 1) if:
 - a manifest row lacks license/provenance, or has a licence outside the allowlist, or an unverified downloaded row;
 - a downloaded source dir under ArtSource/Downloads has no manifest row;
 - a runtime texture/model lacks a provenance chain to a manifest row.
Allowlist: CC0-1.0 (downloaded), project-owned (procedural/manual)."""
import csv, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
ALLOW = {"CC0-1.0", "project-owned"}
rows = list(csv.DictReader(open(ROOT / "docs/ASSET_MANIFEST.csv"))); ids = {r["id"] for r in rows}; bad = []
for r in rows:
    if r["license"] not in ALLOW: bad.append(f"{r['id']}: licence '{r['license']}' not allowlisted")
    if r["origin"] not in {"downloaded", "procedural", "manual", "ai-generated"}: bad.append(f"{r['id']}: bad origin '{r['origin']}'")
    if r["origin"] == "downloaded" and (not r["source_url"] or not r["license_url"] or not r["verified"]): bad.append(f"{r['id']}: downloaded row missing url/licence_url/verification")
    if r["origin"] == "ai-generated": bad.append(f"{r['id']}: ai-generated assets are not approved yet (deferred until after G1)")
for d in (ROOT / "ArtSource/Downloads").glob("*/*"):
    expect = f"DL-PH-{d.name}" if d.parent.name == "polyhaven" else f"DL-{d.name}"
    if d.is_dir() and expect not in ids: bad.append(f"downloaded source {d.relative_to(ROOT)} has no manifest row (expected {expect})")
mats = json.load(open(ROOT / "ArtSource/materials.json"))
for name, m in mats.items():
    if name.startswith("_") or "ambientcg" not in m: continue
    if f"DL-{m['ambientcg']}" not in ids: bad.append(f"material {name} uses {m['ambientcg']} with no manifest row")
for t in (ROOT / "Assets/Game15/Generated/Textures").glob("g15_*_albedo.jpg"):
    if t.name[:-11] not in mats: bad.append(f"texture {t.name} not declared in materials.json")
for j in (ROOT / "Assets/Game15/Generated/Models").glob("A-*.json"):
    if json.load(open(j))["id"] not in ids: bad.append(f"model {j.name} has no manifest row")
print(f"manifest rows: {len(rows)}  violations: {len(bad)}")
for b in bad: print("  VIOLATION:", b)
sys.exit(1 if bad else 0)
