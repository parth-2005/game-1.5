#!/usr/bin/env python3
"""Download approved model weights into the git-ignored cache (Tools/ai/models). Approved at Gate A: TripoSR, SDXL base (fp16 files only). Cap: 25 GB total.
Usage: Tools/ai/venv/bin/python Tools/ai/download_models.py [triposr] [sdxl]"""
import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(ROOT / "models" / "hf"))
from huggingface_hub import snapshot_download
JOBS = {
  "triposr": dict(repo_id="stabilityai/TripoSR", allow_patterns=["config.yaml", "model.ckpt"]),
  "sdxl": dict(repo_id="stabilityai/stable-diffusion-xl-base-1.0", allow_patterns=[
      "model_index.json", "scheduler/*", "tokenizer/*", "tokenizer_2/*", "text_encoder/config.json", "text_encoder/model.fp16.safetensors",
      "text_encoder_2/config.json", "text_encoder_2/model.fp16.safetensors", "unet/config.json", "unet/diffusion_pytorch_model.fp16.safetensors",
      "vae/config.json", "vae/diffusion_pytorch_model.fp16.safetensors"]),
}
for name in (sys.argv[1:] or JOBS):
    p = snapshot_download(**JOBS[name]); print(name, "->", p, flush=True)
