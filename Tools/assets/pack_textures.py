#!/usr/bin/env python3
"""Pack downloaded PBR maps into Unity URP/Lit-ready textures under Assets/Game15/Generated/Textures (deterministic, idempotent).
<name>_albedo.jpg (sRGB), <name>_normal.jpg (OpenGL normal), <name>_ms.png (R=metallic, A=smoothness=1-roughness), <name>_ao.jpg (optional)."""
import json, pathlib, shutil, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets" / "Game15" / "Generated" / "Textures"

def main():
    mats = json.load(open(ROOT / "ArtSource" / "materials.json")); OUT.mkdir(parents=True, exist_ok=True); n = 0
    for name, m in mats.items():
        if name.startswith("_") or "ambientcg" not in m: continue
        src = ROOT / "ArtSource" / "Downloads" / "ambientcg" / m["ambientcg"]
        if m.get("desaturate"):   # neutral base so colour-wash variants can tint it without inheriting the source hue
            im = Image.open(src / "Color.jpg").convert("RGB"); g = np.asarray(im.convert("L"), dtype=np.float32); g = np.clip((g - g.mean()) * 1.1 + 165, 0, 255).astype(np.uint8)
            Image.fromarray(np.stack([g, g, g], -1)).save(OUT / f"{name}_albedo.jpg", quality=92)
        else: shutil.copyfile(src / "Color.jpg", OUT / f"{name}_albedo.jpg")
        shutil.copyfile(src / "NormalGL.jpg", OUT / f"{name}_normal.jpg")
        if (src / "AmbientOcclusion.jpg").exists(): shutil.copyfile(src / "AmbientOcclusion.jpg", OUT / f"{name}_ao.jpg")
        rough = np.asarray(Image.open(src / "Roughness.jpg").convert("L"), dtype=np.uint8)
        metal = np.asarray(Image.open(src / "Metalness.jpg").convert("L"), dtype=np.uint8) if (src / "Metalness.jpg").exists() \
            else np.full_like(rough, int(round(m.get("metallic", 0.0) * 255)))
        if m.get("metallic", None) == 0.0: metal = np.zeros_like(rough)   # config forces dielectric (e.g. concrete set ships a noisy metalness map)
        rgba = np.stack([metal, np.zeros_like(rough), np.zeros_like(rough), 255 - rough], axis=-1)
        Image.fromarray(rgba, "RGBA").save(OUT / f"{name}_ms.png", optimize=False, compress_level=6); n += 1
    arr = [{"name": k, "tile_m": v.get("tile_m", 1.0), "tint": v.get("tint", [1, 1, 1]), "special": v.get("special", ""), "textureOf": v.get("texture_of", ""),
            "hasAo": (OUT / f"{v.get('texture_of', k)}_ao.jpg").exists()} for k, v in mats.items() if not k.startswith("_")]
    (OUT / "materials.json").write_text(json.dumps({"materials": arr}, indent=2, sort_keys=True))
    print("packed", n, "materials ->", OUT)

main()
