#!/usr/bin/env python3
"""SDXL base (fp16, local cache) image generation, TWO-PHASE to bound system RAM on a 16 GB machine (a single-pass run peaked at 7.7 GB RSS and was killed by the kernel OOM-killer).
Phase 1: load text encoders only, encode all prompts, free them. Phase 2: load UNet+VAE only, sample with cached embeddings (model CPU offload + VAE tiling).
Usage: sdxl_gen.py [--only P01,P02] [--size 1024] [--steps 25] [--seed 1234]. Writes ArtSource/AI/inputs/<id>_<name>.png + ArtSource/AI/metrics/sdxl_<id>.json (git-ignored)."""
import argparse, gc, json, os, pathlib, resource, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ["HF_HOME"] = str(ROOT / "Tools/ai/models/hf"); os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from diffusers import StableDiffusionXLPipeline
REPO = "stabilityai/stable-diffusion-xl-base-1.0"; NEG = "text, watermark, logo, blurry, people, multiple objects, cropped"
ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--size", type=int, default=1024); ap.add_argument("--steps", type=int, default=25); ap.add_argument("--seed", type=int, default=1234)
a = ap.parse_args(); spec = json.load(open(ROOT / "Tools/ai/eval_assets.json")); only = set(filter(None, a.only.split(",")))
items = [it for it in spec["assets"] if not only or it["id"] in only]
out = ROOT / "ArtSource/AI/inputs"; met = ROOT / "ArtSource/AI/metrics"; out.mkdir(parents=True, exist_ok=True); met.mkdir(parents=True, exist_ok=True)
rss = lambda: round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
t0 = time.time()
enc = StableDiffusionXLPipeline.from_pretrained(REPO, unet=None, vae=None, torch_dtype=torch.float16, variant="fp16", use_safetensors=True).to("cuda")
emb = {}
for it in items:
    with torch.no_grad(): emb[it["id"]] = [t.cpu() for t in enc.encode_prompt(prompt=f"{it['prompt']}, {spec['style']}", negative_prompt=NEG, device="cuda")]
del enc; gc.collect(); torch.cuda.empty_cache(); enc_s = time.time() - t0; print(f"phase1 encoded {len(emb)} prompts in {enc_s:.1f}s; peak RSS so far {rss()} MB", flush=True)
t1 = time.time()
pipe = StableDiffusionXLPipeline.from_pretrained(REPO, text_encoder=None, text_encoder_2=None, tokenizer=None, tokenizer_2=None, torch_dtype=torch.float16, variant="fp16", use_safetensors=True)
pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling(); load_s = time.time() - t1; print(f"phase2 loaded in {load_s:.1f}s; peak RSS {rss()} MB", flush=True)
for it in items:
    pe, npe, ppe, nppe = [t.to("cuda", torch.float16) for t in emb[it["id"]]]
    torch.cuda.reset_peak_memory_stats(); t2 = time.time()
    img = pipe(prompt_embeds=pe, negative_prompt_embeds=npe, pooled_prompt_embeds=ppe, negative_pooled_prompt_embeds=nppe, num_inference_steps=a.steps, height=a.size, width=a.size,
               generator=torch.Generator("cpu").manual_seed(a.seed)).images[0]
    dt = time.time() - t2; img.save(out / f"{it['id']}_{it['name']}.png")
    m = dict(id=it["id"], seconds=round(dt, 1), peak_vram_mb=round(torch.cuda.max_memory_allocated() / 1048576), peak_rss_mb=rss(), size=a.size, steps=a.steps, seed=a.seed, phase1_encode_s=round(enc_s, 1), load_s=round(load_s, 1),
             method="two-phase: text encoders freed before UNet/VAE load; model_cpu_offload + vae_tiling", diffusers=__import__("diffusers").__version__)
    json.dump(m, open(met / f"sdxl_{it['id']}.json", "w")); print(m, flush=True)
