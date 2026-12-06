#!/usr/bin/env python3
"""Stable Fast 3D feasibility run (isolated py3.11 + CUDA-12 env). Own GrabCut segmentation (no rembg weights). Usage: PYTHONPATH=Tools/ai/shims:Tools/ai/models/stable-fast-3d Tools/ai/venv_sf3d/bin/python Tools/ai/sf3d_run.py [--only P01,P04,P11] [--res 1024]
Writes ArtSource/AI/sf3d/<id>_<name>.glb (UV-unwrapped, textured, PBR params) + metrics/sf3d_<id>.json. Gated weights need the owner's HF token (read from ~/.cache/huggingface/token, never printed)."""
import argparse, json, os, pathlib, resource, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ["HF_HOME"] = str(ROOT / "Tools/ai/models/hf"); tp = pathlib.Path.home() / ".cache/huggingface/token"
if tp.exists(): os.environ["HF_TOKEN"] = tp.read_text().strip()
import numpy as np, torch, cv2
from PIL import Image
from scipy import ndimage
from sf3d.system import SF3D
from sf3d.utils import resize_foreground
ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--res", type=int, default=1024); ap.add_argument("--bf16", action="store_true", help="cast weights to bfloat16 (memory optimisation)"); a = ap.parse_args(); only = set(filter(None, a.only.split(",")))
spec = json.load(open(ROOT / "Tools/ai/eval_assets.json")); inp = ROOT / "ArtSource/AI/inputs"; out = ROOT / "ArtSource/AI/sf3d"; met = ROOT / "ArtSource/AI/metrics"; out.mkdir(parents=True, exist_ok=True)
def segment(im):
    rgb = np.asarray(im.convert("RGB")); h, w, _ = rgb.shape; m = np.zeros((h, w), np.uint8); bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), m, (int(w * .04), int(h * .04), int(w * .92), int(h * .92)), bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    mask = ndimage.binary_opening((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD), iterations=2); lab, n = ndimage.label(mask); sizes = ndimage.sum(mask, lab, range(1, n + 1))
    mask = ndimage.binary_fill_holes(lab == (1 + int(np.argmax(sizes)))); return Image.fromarray(np.dstack([rgb, (mask * 255).astype(np.uint8)]), "RGBA")
rss = lambda: round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
t0 = time.time(); model = SF3D.from_pretrained("stabilityai/stable-fast-3d", config_name="config.yaml", weight_name="model.safetensors"); model = model.to(torch.bfloat16) if a.bf16 else model; model.to("cuda"); model.eval(); load_s = time.time() - t0
print(f"loaded {load_s:.1f}s VRAM {torch.cuda.memory_allocated()/1048576:.0f} MB RSS {rss()} MB", flush=True)
for it in spec["assets"]:
    if only and it["id"] not in only: continue
    f = inp / f"{it['id']}_{it['name']}.png"; m = dict(id=it["id"], res=a.res, bf16=a.bf16, load_s=round(load_s, 1))
    try:
        image = resize_foreground(segment(Image.open(f)), 0.85); torch.cuda.reset_peak_memory_stats(); t1 = time.time()
        with torch.no_grad(), torch.autocast(device_type="cuda", dtype=torch.bfloat16): mesh, glob = model.run_image(image, bake_resolution=a.res, remesh="none", vertex_count=-1)
        dt = time.time() - t1; mesh.export(str(out / f"{it['id']}_{it['name']}.glb"), include_normals=True)
        m.update(ok=True, generate_s=round(dt, 1), peak_vram_mb=round(torch.cuda.max_memory_allocated() / 1048576), tris=int(len(mesh.faces)), verts=int(len(mesh.vertices)), has_uv=bool(getattr(mesh.visual, "uv", None) is not None), watertight=bool(mesh.is_watertight))
    except Exception as e: m.update(ok=False, error=f"{type(e).__name__}: {str(e)[:240]}")
    m["peak_rss_mb"] = rss(); json.dump(m, open(met / f"sf3d_{it['id']}.json", "w")); print(m, flush=True); torch.cuda.empty_cache()
