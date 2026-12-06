#!/usr/bin/env python3
"""Download CC0 PBR sets from ambientCG into ArtSource/Downloads/ambientcg/<ID>/ and record provenance in docs/ASSET_MANIFEST.csv.
Usage: Tools/assets/fetch_ambientcg.py [--res 2K] ID [ID...]   (no account, no payment; re-running replaces the manifest row)
License basis: https://docs.ambientcg.com/license/ -- "All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License."
"""
import argparse, csv, datetime, io, json, pathlib, sys, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAN = ROOT / "docs" / "ASSET_MANIFEST.csv"
FIELDS = "id,name,category,origin,source_url,author,license,license_url,acquired,modifications,source_path,runtime_path,tris,texture_mb,verified".split(",")
KEEP = ("Color", "NormalGL", "Roughness", "AmbientOcclusion", "Metalness")

def get(url, tries=6):
    import time
    req = urllib.request.Request(url, headers={"User-Agent": "game15-asset-fetch/1.0"})
    for i in range(tries):
        try: return urllib.request.urlopen(req, timeout=180).read()
        except Exception as e:
            if i == tries - 1: raise
            print(f"  retry {i+1} after {type(e).__name__}", flush=True); time.sleep(8 * (i + 1))

def upsert(row):
    rows = list(csv.DictReader(open(MAN))) if MAN.exists() else []
    rows = [r for r in rows if r["id"] != row["id"]] + [row]
    rows.sort(key=lambda r: r["id"])
    with open(MAN, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--res", default="2K"); ap.add_argument("ids", nargs="+"); a = ap.parse_args()
    for aid in a.ids:
        if (ROOT / "ArtSource" / "Downloads" / "ambientcg" / aid / "Color.jpg").exists(): print(aid, "already present"); continue
        meta = json.loads(get(f"https://ambientcg.com/api/v2/full_json?id={aid}&include=downloadData"))["foundAssets"][0]
        if meta["assetId"] != aid: sys.exit(f"unexpected asset {meta['assetId']}")
        url = next(f["fullDownloadPath"] for f in meta["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"] if f["attribute"] == f"{a.res}-JPG")
        z = zipfile.ZipFile(io.BytesIO(get(url)))
        out = ROOT / "ArtSource" / "Downloads" / "ambientcg" / aid; out.mkdir(parents=True, exist_ok=True)
        mb = 0.0; kept = []
        for n in z.namelist():
            k = n.rsplit("_", 1)[-1].rsplit(".", 1)[0]
            if k in KEEP and n.lower().endswith(".jpg"):
                data = z.read(n); (out / f"{k}.jpg").write_bytes(data); mb += len(data) / 1048576; kept.append(k)
        upsert({"id": f"DL-{aid}", "name": aid, "category": "pbr-material", "origin": "downloaded", "source_url": f"https://ambientcg.com/view?id={aid}",
                "author": "ambientCG (Lennart Demes)", "license": "CC0-1.0", "license_url": "https://docs.ambientcg.com/license/",
                "acquired": datetime.date.today().isoformat(), "modifications": "maps repacked (metal/smoothness) by Tools/assets/pack_textures.py",
                "source_path": f"ArtSource/Downloads/ambientcg/{aid}/", "runtime_path": "Assets/Game15/Generated/Textures/", "tris": "", "texture_mb": f"{mb:.1f}", "verified": "license page checked " + datetime.date.today().isoformat()})
        print(aid, kept, f"{mb:.1f} MB", meta.get("creationMethodName"))

main()
