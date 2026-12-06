#!/usr/bin/env bash
# E1.2 Indian-style kit v2: kit modules -> 12 seeded building layouts -> merged shells -> Unity import/prefabs -> verification (+optional shots). Usage: Tools/regen_v2.sh [N=12] [--shots]
source "$(dirname "$0")/common.sh"; cd "$G15_ROOT"; N=${1:-12}; SHOTS=""; [ "${2:-}" = "--shots" ] && SHOTS="-g15-shots 1"; MD=Assets/Game15/Generated/Models; mkdir -p ArtSource/layouts/v2 Captures/v2
python3 Tools/assets/pack_textures.py | tail -1
blender -b --python ArtSource/Scripts/build_kit.py -- --out $MD --seed 1 --catalog in | { grep -E '^FAIL|Traceback' || true; }
for s in $(seq 1 $N); do
  python3 ArtSource/Scripts/building_layout.py --seed $s --out ArtSource/layouts/v2/building_s$s.json | cut -c1-100
  blender -b --python ArtSource/Scripts/build_building_blender.py -- --layout ArtSource/layouts/v2/building_s$s.json --out $MD | { grep -E '^OK|Traceback|unknown' || true; }
done
python3 Tools/assets/update_manifest_procedural.py
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.AssetPipeline.RunCli -logFile Logs/v2_pipeline.log
SEEDS=$(seq -s, 1 $N)
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.BuildingGenerator.VerifyCli -g15-seeds "$SEEDS" $SHOTS -logFile Logs/v2_verify.log || true
{ grep -E "G15:bld|error CS" Logs/v2_verify.log | grep -v "^UnityEngine" | cut -c1-170; } || true
