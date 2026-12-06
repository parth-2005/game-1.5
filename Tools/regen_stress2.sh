#!/usr/bin/env bash
# Exterior-only v2 shells (A-2001..2012) + Stress2 prefabs/scene. Prerequisite: Tools/regen_v2.sh (full shells + prefabs).
source "$(dirname "$0")/common.sh"; cd "$G15_ROOT"; MD=Assets/Game15/Generated/Models
for s in $(seq 1 12); do blender -b --python ArtSource/Scripts/build_building_blender.py -- --layout ArtSource/layouts/v2/building_s$s.json --out $MD --exterior-only --id A-$((2000+s)) --name building_ext_s$s | { grep -E '^OK|Traceback' || true; }; done
python3 Tools/assets/update_manifest_procedural.py
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.AssetPipeline.RunCli -logFile Logs/stress2_pipeline.log
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.BuildingGenerator.GenerateStress2Cli -logFile Logs/stress2_gen.log
{ grep -E 'G15:bld|error CS' Logs/stress2_gen.log | grep -v '^UnityEngine' | cut -c1-150; } || true
