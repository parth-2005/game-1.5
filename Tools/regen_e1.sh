#!/usr/bin/env bash
# Full E1 source-to-capture pipeline (idempotent). Usage: Tools/regen_e1.sh [--seed N] [--skip-capture]
# Steps: textures -> Blender kit (FBX+sidecars) -> layout JSON -> Unity pipeline (materials, import, prefabs) -> house + scene -> captures.
source "$(dirname "$0")/common.sh"
SEED=1; CAPTURE=1
while [ $# -gt 0 ]; do case "$1" in --seed) SEED=$2; shift 2;; --skip-capture) CAPTURE=0; shift;; *) echo "unknown $1"; exit 2;; esac; done
cd "$G15_ROOT"; T="$G15_ROOT/Logs/e1_timing.tsv"; : > "$T"
step() { local n=$1; shift; local t0=$(date +%s.%N); "$@"; local rc=$?; printf "%s\t%.1f\t%d\n" "$n" "$(echo "$(date +%s.%N) - $t0" | bc)" $rc >> "$T"; [ $rc -eq 0 ] || { echo "STEP FAILED: $n"; exit $rc; }; }
U() { timeout 1200 "$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod "$1" -logFile "$G15_ROOT/Logs/$2.log"; }
step textures        python3 Tools/assets/pack_textures.py
step blender_kit     blender -b --python ArtSource/Scripts/build_kit.py -- --out Assets/Game15/Generated/Models --seed "$SEED"
step layout          python3 ArtSource/Scripts/house_layout.py --seed "$SEED" --out ArtSource/layouts/house_01.json
step unity_pipeline  U Game15.Editor.AssetPipeline.RunCli pipeline
step unity_house     U Game15.Editor.HouseGenerator.GenerateCli house
step blender_house_b blender -b --python ArtSource/Scripts/build_house_blender.py -- --layout ArtSource/layouts/house_01.json --out Assets/Game15/Generated/Models --seed "$SEED"
step unity_pipeline_b U Game15.Editor.AssetPipeline.RunCli pipeline_b
step unity_house_b   U Game15.Editor.HouseGenerator.GenerateBlenderRoute house_b
if [ $CAPTURE = 1 ]; then
  step capture_views      U Game15.Editor.PreviewRenderer.HouseViewsCli preview_views
  step capture_turntables U Game15.Editor.PreviewRenderer.TurntablesCli preview_turn
  step montage python3 Tools/Validation/montage.py
fi
cat "$T"
