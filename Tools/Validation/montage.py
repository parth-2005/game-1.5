#!/usr/bin/env python3
"""Contact sheets for fast visual self-inspection: Captures/house_sheet.png and Captures/turntable_sheet.png."""
import pathlib
from PIL import Image, ImageDraw
R = pathlib.Path(__file__).resolve().parents[2] / "Captures"

def sheet(files, cols, w, h, out, label=True):
    rows = (len(files) + cols - 1) // cols; im = Image.new("RGB", (cols * w, rows * (h + 14)), "white"); d = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        x, y = (i % cols) * w, (i // cols) * (h + 14); im.paste(Image.open(f).convert("RGB").resize((w, h)), (x, y + 14)); d.text((x + 3, y + 1), f.stem, fill="black")
    im.save(out); print(out, im.size)

house = sorted((R / "house").glob("*.png"))
if house: sheet(house, 3, 640, 360, R / "house_sheet.png")
t = sorted((R / "turntables").glob("*_0.png")) 
if t:
    files = []
    for f in t: files += [f, f.with_name(f.name.replace("_0.png", "_1.png"))]
    sheet(files, 8, 200, 200, R / "turntable_sheet.png")
