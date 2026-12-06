#!/usr/bin/env python3
"""Builds URP-ready texture sets + materials_extra.json for (a) AI-generated assets (baked albedo only) and (b) licensed Poly Haven models (albedo, GL normal, metal/smoothness, AO) found in the Generated/Models sidecars."""
import json, pathlib, shutil, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[2]; MD = ROOT / "Assets/Game15/Generated/Models"; TX = ROOT / "Assets/Game15/Generated/Textures"; out = []
for sc in sorted(MD.glob("A-3*.json")):
    s = json.load(open(sc)); mat = s["meta"].get("material"); 
    if not mat: continue
    if s["origin"] == "ai-generated":
        out.append({"name": mat, "albedo": s["meta"]["albedo"], "normal": "", "ms": "", "ao": "", "smooth": 0.3, "metal": 0.0})
    else:   # licensed glTF
        src = ROOT / s["params"]["source"].replace("polyhaven.com/a/", "ArtSource/Downloads/polyhaven/"); gl = json.load(open(next(src.glob("*_1k.gltf")))); m = gl["materials"][0]; pbr = m.get("pbrMetallicRoughness", {})
        img = lambda t: src / gl["images"][gl["textures"][t["index"]]["source"]]["uri"] if t else None
        base, nrm, mr, ao = img(pbr.get("baseColorTexture")), img(m.get("normalTexture")), img(pbr.get("metallicRoughnessTexture")), img(m.get("occlusionTexture"))
        n = mat; shutil.copyfile(base, TX / f"{n}_albedo{base.suffix}")
        if nrm: shutil.copyfile(nrm, TX / f"{n}_normal{nrm.suffix}")
        if mr:
            a = np.asarray(Image.open(mr).convert("RGB")); metal, rough = a[..., 2], a[..., 1]
            Image.fromarray(np.stack([metal, np.zeros_like(metal), np.zeros_like(metal), 255 - rough], -1), "RGBA").save(TX / f"{n}_ms.png")
        if ao: shutil.copyfile(ao, TX / f"{n}_ao{ao.suffix}") if False else Image.fromarray(np.asarray(Image.open(ao).convert("RGB"))[..., 0]).save(TX / f"{n}_ao.png")
        out.append({"name": n, "albedo": f"{n}_albedo{base.suffix}", "normal": f"{n}_normal{nrm.suffix}" if nrm else "", "ms": f"{n}_ms.png" if mr else "", "ao": f"{n}_ao.png" if ao else "", "smooth": 1.0, "metal": 1.0})
json.dump({"materials": out}, open(TX / "materials_extra.json", "w"), indent=1); print("extra materials:", [o["name"] for o in out])
