#!/usr/bin/env python3
"""Fetch openly licensed REFERENCE photographs from Wikimedia Commons into the git-ignored board (never production assets).
Usage: fetch_references.py [--pick SLOT=N ...]   Writes ArtSource/References/board/<slot>_*.jpg, candidates sheet, and ArtSource/References/board/sources.json"""
import argparse, json, pathlib, re, sys, urllib.parse, urllib.request, io
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[2]; BOARD = ROOT / "ArtSource/References/board"; BOARD.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "game15-reference-fetch/1.0 (private research; reference images only)"}
OK = re.compile(r"^(CC0|Public domain|PD|CC BY(?:-SA)?(?: \d\.\d)?(?: .*)?)", re.I)
SLOTS = {
 "R06_india_apartment_buildings": ["apartment building India residential", "residential apartment complex Mumbai", "apartment buildings Pune balconies"],
 "R07_india_mixed_use_shops_residential": ["Pune Laxmi Road shops", "Ahmedabad old city street shops", "Surat street shops buildings", "Mumbai Fort buildings shops street", "Kolkata shops buildings street", "Mumbai building shops ground floor residential above", "commercial complex shops Ahmedabad", "market street building shops apartments Gujarat", "shops ground floor residential building India street", "commercial residential building shops Mumbai", "market street shops apartments India"],
 "R08_india_industrial_workshop": ["industrial shed Gujarat", "godown warehouse India", "workshop shed Mumbai", "industrial shed India corrugated roof", "warehouse workshop India", "factory building India sheet roof"],
 "R09_india_coastal_residential": ["Konkan house tiled roof", "Goa house balcony", "coastal village houses Maharashtra Mangalore tiles"],
 "R11_india_rooftop_utilities": ["rooftop water tanks India", "terrace water tank building Mumbai", "rooftop Mumbai skyline water tanks antennas"],
 "R12_india_street_composition": ["street scene Mumbai buildings", "Indian town street shops overhead wires", "street Gujarat town buildings"],
}
import time
def get(req, timeout=120):
    for i in range(6):
        try:
            time.sleep(2.0); return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            wait = int(e.headers.get("Retry-After", 20 * (i + 1))); print("  429, waiting", wait, "s", flush=True); time.sleep(wait)
    raise RuntimeError("rate limited")
def api(**p):
    p.update(format="json"); u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p)
    return json.loads(get(urllib.request.Request(u, headers=UA), 60))
def candidates(q, n=8):
    d = api(action="query", generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=n * 3, prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=1600)
    out = []
    for pg in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda x: x.get("index", 99)):
        ii = pg.get("imageinfo", [{}])[0]; md = ii.get("extmetadata", {}); lic = md.get("LicenseShortName", {}).get("value", "")
        if ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 1400 or not OK.match(lic): continue
        if re.search(r"\.(svg|tif)|sketch|drawing|painting|map|diagram|plan|logo|stamp|poster|illustration|engraving|postcard", pg["title"], re.I): continue
        out.append(dict(title=pg["title"], page="https://commons.wikimedia.org/wiki/" + urllib.parse.quote(pg["title"].replace(" ", "_")), thumb=ii.get("thumburl"), author=re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "unknown")).strip(), licence=lic, licence_url=md.get("LicenseUrl", {}).get("value", ""), size=(ii["width"], ii["height"])))
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pick", nargs="*", default=[]); ap.add_argument("--only", nargs="*", default=[]); a = ap.parse_args(); pick = dict(x.split("=") for x in a.pick)
    src = json.load(open(BOARD / "sources.json")) if (BOARD / "sources.json").exists() else {}
    sheet = []
    for slot, queries in SLOTS.items():
        if a.only and slot.split("_")[0] not in a.only: continue
        cands = []
        for q in queries:
            for c in candidates(q):
                if all(c["title"] != x["title"] for x in cands): cands.append(c)
        cands = cands[:6]; idx = int(pick.get(slot.split("_")[0], 0))
        if not cands: print(slot, "NO CANDIDATES"); continue
        c = cands[idx]; data = get(urllib.request.Request(c["thumb"], headers=UA))
        fn = BOARD / f"{slot}.jpg"; fn.write_bytes(data)
        src[slot] = {**c, "fetched": "2026-12-06", "purpose": "private visual reference for rubric scoring (not a production asset)", "candidates_considered": [x["title"] for x in cands]}
        print(slot, "->", c["title"], "|", c["licence"], "|", c["author"][:40], "| cand idx", idx, "of", len(cands))
        im = Image.open(io.BytesIO(data)).convert("RGB").resize((480, 320)); sheet.append((slot, im))
    json.dump(src, open(BOARD / "sources.json", "w"), indent=1)
    if sheet:
        S = Image.new("RGB", (480 * 3, 320 * 2)); [S.paste(im, ((i % 3) * 480, (i // 3) * 320)) for i, (_, im) in enumerate(sheet)]; S.save(BOARD / "_new_slots_sheet.jpg")
main()
