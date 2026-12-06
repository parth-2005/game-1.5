#!/usr/bin/env python3
"""Procedural monsoon grime-streak texture (RGBA, original work): dark vertical run-off streaks fading downward. Output: Assets/Game15/Generated/Textures/g15_in_grime_albedo.png (deterministic)."""
import numpy as np, pathlib
from PIL import Image
OUT = pathlib.Path(__file__).resolve().parents[2] / "Assets/Game15/Generated/Textures"; OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(15); W, H = 256, 512
alpha = np.zeros((H, W), np.float32)
for _ in range(14):
    x = rng.integers(20, W - 20); w = rng.integers(3, 14); L = rng.integers(180, 500); a = rng.uniform(0.25, 0.7)
    ys = np.arange(H); prof = np.clip(1 - ys / L, 0, 1) ** 1.6 * a
    xs = np.arange(W); prof_x = np.exp(-((xs - x) ** 2) / (2 * (w / 2.2) ** 2))
    alpha = np.maximum(alpha, np.outer(prof, prof_x))
alpha *= np.clip(rng.normal(1.0, 0.25, (H, W)), 0.3, 1.4); alpha = np.clip(alpha * np.clip(np.arange(W)[None, :] / 12, 0, 1) * np.clip((W - np.arange(W))[None, :] / 12, 0, 1), 0, 0.75)
rgb = np.zeros((H, W, 3), np.float32); rgb[:] = (0.16, 0.14, 0.11); rgb += rng.normal(0, 0.02, rgb.shape)
Image.fromarray(np.dstack([np.clip(rgb, 0, 1) * 255, np.clip(alpha * 1.25, 0, 0.9) * 255]).astype(np.uint8), "RGBA").save(OUT / "g15_in_grime_albedo.png")
print("wrote grime texture")
