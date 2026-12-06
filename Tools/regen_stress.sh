#!/usr/bin/env bash
# Builds the E1.2 WS1 stress assets: 4 seeded layouts -> merged full shells (A-0051..54) + exterior-only shells (A-0061..64) -> prefabs -> Stress scene.
source "$(dirname "$0")/common.sh"; cd "$G15_ROOT"; mkdir -p ArtSource/layouts/variants
for s in 1 2 3 4; do
  python3 ArtSource/Scripts/house_layout.py --seed $s --out ArtSource/layouts/variants/house_s$s.json >/dev/null
  blender -b --python ArtSource/Scripts/build_house_blender.py -- --layout ArtSource/layouts/variants/house_s$s.json --out Assets/Game15/Generated/Models --seed $s --id A-005$s --name house_shell_s$s | grep '^OK'
  blender -b --python ArtSource/Scripts/build_house_blender.py -- --layout ArtSource/layouts/variants/house_s$s.json --out Assets/Game15/Generated/Models --seed $s --id A-006$s --name house_exterior_s$s --exterior-only | grep '^OK'
done
python3 Tools/assets/update_manifest_procedural.py
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.AssetPipeline.RunCli -logFile Logs/stress_pipeline.log
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.HouseGenerator.GenerateStressCli -logFile Logs/stress_gen.log
grep -E 'G15:stress|error CS' Logs/stress_gen.log | head -3
