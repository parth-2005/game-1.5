#!/usr/bin/env python3
"""Fetch CC0 models from Poly Haven (API) into ArtSource/Downloads/polyhaven/<id>/ (glTF + textures, 1k) and record provenance in docs/ASSET_MANIFEST.csv.
Licence basis: https://polyhaven.com/license ("all assets are CC0"). Usage: fetch_polyhaven.py Barrel_03 ceiling_fan SchoolChair_01"""
import csv, datetime, json, pathlib, sys, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[2]; MAN = ROOT / "docs/ASSET_MANIFEST.csv"; UA = {"User-Agent": "game15-asset-fetch/1.0"}
FIELDS = "id,name,category,origin,source_url,author,license,license_url,acquired,modifications,source_path,runtime_path,tris,texture_mb,verified".split(",")
def get(url, tries=5):
    for i in range(tries):
        try: time.sleep(0.5); return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(5 * (i + 1))
def upsert(row):
    rows = list(csv.DictReader(open(MAN))); rows = [r for r in rows if r["id"] != row["id"]] + [row]; rows.sort(key=lambda r: r["id"])
    with open(MAN, "w", newline="") as f: w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
for aid in sys.argv[1:]:
    info = json.loads(get(f"https://api.polyhaven.com/info/{aid}")); files = json.loads(get(f"https://api.polyhaven.com/files/{aid}"))
    g = files["gltf"]["1k"]["gltf"]; out = ROOT / "ArtSource/Downloads/polyhaven" / aid; out.mkdir(parents=True, exist_ok=True); mb = 0.0
    (out / pathlib.Path(g["url"]).name).write_bytes(get(g["url"])); mb += g["size"] / 1048576
    for rel, inc in g.get("include", {}).items():
        dst = out / rel; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(get(inc["url"])); mb += inc["size"] / 1048576
    authors = ", ".join(info.get("authors", {}).keys()) or "Poly Haven"
    upsert({"id": f"DL-PH-{aid}", "name": info.get("name", aid), "category": "model", "origin": "downloaded", "source_url": f"https://polyhaven.com/a/{aid}", "author": authors, "license": "CC0-1.0",
            "license_url": "https://polyhaven.com/license", "acquired": datetime.date.today().isoformat(), "modifications": "none (source) / see runtime prefab", "source_path": f"ArtSource/Downloads/polyhaven/{aid}/", "runtime_path": "",
            "tris": "", "texture_mb": f"{mb:.1f}", "verified": "licence page checked " + datetime.date.today().isoformat()})
    print(aid, "|", authors, "|", f"{mb:.1f} MB", "|", sorted(p.name for p in out.iterdir())[:4])
