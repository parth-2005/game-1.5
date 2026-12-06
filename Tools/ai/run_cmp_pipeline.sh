#!/usr/bin/env bash
# Four-route comparison pipeline for the pool subset (P01 oil drum, P04 plastic chair, P11 ceiling fan): A procedural, B detailed Blender, C AI (TripoSR; SF3D if available), D licensed (Poly Haven).
# Every route ends in the same finishing: scale/pivot, LODs, ADR-003 FBX, sidecar, CoACD collision boxes, Unity prefab. Per-step timings are written to the sidecars / Logs.
source "$(dirname "$0")/../common.sh"; cd "$G15_ROOT"; MD=Assets/Game15/Generated/Models; TX=Assets/Game15/Generated/Textures; PY=Tools/ai/venv/bin/python
rm -f Logs/unity_prefab_times.tsv
blender -b --python ArtSource/Scripts/build_cmp_props.py -- --out $MD | { grep -E '^OK|Traceback' || true; }
for spec in "barrel_03:A-3401:oil_drum_PH" "SchoolChair_01:A-3402:plastic_chair_PH" "ceiling_fan:A-3403:ceiling_fan_PH"; do IFS=: read src id nm <<< "$spec"
  blender -b --python Tools/ai/blender_import_licensed.py -- --gltf "$(ls ArtSource/Downloads/polyhaven/$src/*_1k.gltf)" --id $id --name $nm --out $MD --source "polyhaven.com/a/$src" | { grep -E '^OK|Traceback' || true; }; done
for spec in "P01:oil_drum:A-3001:oil_drum_AI:0.9:2500" "P04:plastic_chair:A-3002:plastic_chair_AI:0.8:4000" "P11:ceiling_fan:A-3003:ceiling_fan_AI:0.5:8000"; do IFS=: read pid nm id name h tr <<< "$spec"
  asp=$(python3 -c "import json;print(json.load(open('ArtSource/AI/aspects.json'))['$pid'])"); pr=$(python3 -c "import json;print([a['prompt'] for a in json.load(open('Tools/ai/eval_assets.json'))['assets'] if a['id']=='$pid'][0])")
  blender -b --python Tools/ai/blender_cleanup.py -- --in ArtSource/AI/triposr/${pid}_${nm}.glb --id $id --name $name --height $h --tris $tr --aspect $asp --out $MD --prompt "$pr" --seed 1234 | { grep -E '^OK|Traceback' || true; }; done
for pid in P01:oil_drum:A-3011:oil_drum_SF3D:0.9:2500 P04:plastic_chair:A-3012:plastic_chair_SF3D:0.8:4000 P11:ceiling_fan:A-3013:ceiling_fan_SF3D:0.5:8000; do IFS=: read pid nm id name h tr <<< "$pid"
  [ -f ArtSource/AI/sf3d/${pid}_${nm}.glb ] || continue; asp=$(python3 -c "import json;print(json.load(open('ArtSource/AI/aspects.json'))['$pid'])"); pr=$(python3 -c "import json;print([a['prompt'] for a in json.load(open('Tools/ai/eval_assets.json'))['assets'] if a['id']=='$pid'][0])")
  blender -b --python Tools/ai/blender_cleanup.py -- --in ArtSource/AI/sf3d/${pid}_${nm}.glb --id $id --name $name --height $h --tris $tr --aspect $asp --out $MD --prompt "$pr" --seed 1234 --model SF3D | { grep -E '^OK|Traceback' || true; }; done
mv -f $MD/g15_ai_*_albedo.png $TX/ 2>/dev/null || true
for j in $MD/A-30*.json $MD/A-34*.json; do o="${j%.json}_lod0.obj"; [ -f "$o" ] && $PY Tools/ai/coacd_boxes.py "$o" "$j" | sed "s|^|coacd $(basename $j .json): |"; done
python3 Tools/assets/prep_extra_materials.py
python3 Tools/assets/update_manifest_procedural.py; python3 Tools/Validation/check_licenses.py | tail -3
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.AssetPipeline.RunCli -logFile Logs/cmp_pipeline.log
"$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod Game15.Editor.PreviewRenderer.TurntablesCli -g15-ids A-31,A-32,A-30,A-34 -g15-out Captures/cmp -logFile Logs/cmp_turn.log
{ grep -E 'error CS|Exception' Logs/cmp_pipeline.log Logs/cmp_turn.log | head -3; } || true
