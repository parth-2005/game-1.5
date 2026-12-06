#!/usr/bin/env bash
# E1 scalability/variation test: N seeded houses. Usage: Tools/variation_test.sh [N=12]. Writes benchmarks/E1_variation.json and Captures/variants_sheet.png
source "$(dirname "$0")/common.sh"; N=${1:-12}; cd "$G15_ROOT"
mkdir -p ArtSource/layouts/variants; SEEDS=$(seq -s, 1 "$N"); : > Logs/variation_py.tsv
for s in $(seq 1 "$N"); do
  t0=$(date +%s.%N); python3 ArtSource/Scripts/house_layout.py --seed "$s" --out ArtSource/layouts/variants/house_s$s.json >/dev/null; t1=$(date +%s.%N)
  blender -b --python ArtSource/Scripts/build_house_blender.py -- --layout ArtSource/layouts/variants/house_s$s.json --out /tmp/g15_variant_models --seed "$s" >/dev/null 2>&1; t2=$(date +%s.%N)
  printf "%d\t%.3f\t%.3f\n" "$s" "$(echo "$t1 - $t0" | bc)" "$(echo "$t2 - $t1" | bc)" >> Logs/variation_py.tsv
done
timeout 3000 "$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.VariationRunner.Cli -g15-seeds "$SEEDS" -logFile Logs/variation.log && rc=0 || rc=$?
python3 - <<'PY'
import json, pathlib, PIL.Image as I
R = pathlib.Path("."); d = json.load(open("benchmarks/E1_variation.json")); py = {int(l.split("\t")[0]): (float(l.split("\t")[1]), float(l.split("\t")[2])) for l in open("Logs/variation_py.tsv")}
for r in d["results"]: r["layout_seconds"], r["blender_route_b_seconds"] = py[r["seed"]]
json.dump(d, open("benchmarks/E1_variation.json", "w"), indent=2)
fs = sorted(pathlib.Path("Captures/variants").glob("house_s*.png"), key=lambda p: int(p.stem.split("_s")[1]))
if fs:
    cols = 4; w, h = 480, 270; rows = (len(fs) + cols - 1) // cols; im = I.new("RGB", (cols * w, rows * h))
    for i, f in enumerate(fs): im.paste(I.open(f).convert("RGB").resize((w, h)), ((i % cols) * w, (i // cols) * h))
    im.save("Captures/variants_sheet.png")
print(sum(1 for r in d["results"] if r["ok"]), "/", len(d["results"]), "variants OK; unity total %.1fs" % d["totalUnitySeconds"])
PY
exit $rc
