#!/usr/bin/env python3
"""TripoSR image->mesh with metrics. No rembg (it would download extra weights): crude border-colour segmentation instead (limitation recorded).
Usage: triposr_run.py [--only P01,..] [--res 256] [--chunk 8192]. Outputs ArtSource/AI/triposr/<id>_<name>.glb + metrics/triposr_<id>.json (git-ignored)."""
import argparse, json, os, pathlib, resource, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ["HF_HOME"] = str(ROOT / "Tools/ai/models/hf")
sys.path.insert(0, str(ROOT / "Tools/ai/shims")); sys.path.insert(0, str(ROOT / "Tools/ai/models/TripoSR"))
import numpy as np, torch, trimesh
from PIL import Image
from scipy import ndimage
from tsr.system import TSR
def resize_foreground(image, ratio):
    """Same behaviour as tsr.utils.resize_foreground (crop to alpha bbox, pad to square so the object fills `ratio`), reimplemented to avoid importing rembg/numba."""
    a = np.array(image); assert a.shape[-1] == 4; ys, xs = np.where(a[..., 3] > 0)
    y1, y2, x1, x2 = ys.min(), ys.max(), xs.min(), xs.max(); fg = a[y1:y2, x1:x2]
    s = max(fg.shape[0], fg.shape[1]); ph0, pw0 = (s - fg.shape[0]) // 2, (s - fg.shape[1]) // 2; ph1, pw1 = s - fg.shape[0] - ph0, s - fg.shape[1] - pw0
    n = np.pad(fg, ((ph0, ph1), (pw0, pw1), (0, 0)), mode="constant", constant_values=((0, 0), (0, 0), (0, 0))); size = int(n.shape[0] / ratio)
    ph, pw = (size - n.shape[0]) // 2, (size - n.shape[1]) // 2
    return Image.fromarray(np.pad(n, ((ph, size - n.shape[0] - ph), (pw, size - n.shape[1] - pw), (0, 0)), mode="constant", constant_values=((0, 0), (0, 0), (0, 0))))
ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--res", type=int, default=256); ap.add_argument("--chunk", type=int, default=8192); ap.add_argument("--fg", type=float, default=0.85)
a = ap.parse_args(); spec = json.load(open(ROOT / "Tools/ai/eval_assets.json")); only = set(filter(None, a.only.split(",")))
inp = ROOT / "ArtSource/AI/inputs"; out = ROOT / "ArtSource/AI/triposr"; met = ROOT / "ArtSource/AI/metrics"; out.mkdir(parents=True, exist_ok=True)
def segment(im):
    """GrabCut (OpenCV, no model weights): rectangle init around the central object, then largest component + hole fill."""
    import cv2
    rgb = np.asarray(im.convert("RGB")); h, w, _ = rgb.shape; m = np.zeros((h, w), np.uint8); r = (int(w * 0.04), int(h * 0.04), int(w * 0.92), int(h * 0.92))
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), m, r, bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    mask = (m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD); mask = ndimage.binary_opening(mask, iterations=2); lab, n = ndimage.label(mask)
    if n == 0: return im.convert("RGBA")
    sizes = ndimage.sum(mask, lab, range(1, n + 1)); mask = ndimage.binary_fill_holes(lab == (1 + int(np.argmax(sizes))))
    return Image.fromarray(np.dstack([rgb, (mask * 255).astype(np.uint8)]), "RGBA")
rss = lambda: round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
t0 = time.time(); model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt"); model.renderer.set_chunk_size(a.chunk); model.to("cuda"); load_s = time.time() - t0
print(f"loaded in {load_s:.1f}s; VRAM after load {torch.cuda.memory_allocated()/1048576:.0f} MB; RSS {rss()} MB", flush=True)
for it in spec["assets"]:
    if only and it["id"] not in only: continue
    f = inp / f"{it['id']}_{it['name']}.png"
    if not f.exists(): continue
    m = dict(id=it["id"], res=a.res, chunk=a.chunk)
    try:
        t1 = time.time(); img = resize_foreground(segment(Image.open(f)), a.fg); arr = np.asarray(img).astype(np.float32) / 255.0; arr = arr[:, :, :3] * arr[:, :, 3:4] + (1 - arr[:, :, 3:4]) * 0.5
        image = Image.fromarray((arr * 255).astype(np.uint8)); image.save(out / f"{it['id']}_input.png"); seg_s = time.time() - t1
        torch.cuda.reset_peak_memory_stats(); t2 = time.time()
        with torch.no_grad(): codes = model([image], device="cuda"); mesh = model.extract_mesh(codes, True, resolution=a.res)[0]
        gen_s = time.time() - t2; mesh.export(str(out / f"{it['id']}_{it['name']}.glb"))
        m.update(ok=True, segment_s=round(seg_s, 2), generate_s=round(gen_s, 1), peak_vram_mb=round(torch.cuda.max_memory_allocated() / 1048576), tris=len(mesh.faces), verts=len(mesh.vertices),
                 watertight=bool(mesh.is_watertight), has_vertex_colors=True, has_uv=False, components=len(mesh.split(only_watertight=False)), extents_unit=[round(float(x), 3) for x in mesh.extents])
        del codes
    except Exception as e:
        m.update(ok=False, error=f"{type(e).__name__}: {str(e)[:200]}")
    m["peak_rss_mb"] = rss(); json.dump(m, open(met / f"triposr_{it['id']}.json", "w")); print(m, flush=True); torch.cuda.empty_cache()
