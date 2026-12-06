#!/usr/bin/env bash
# E1 benchmark set: modular vs Blender-route house, exterior vs interior camera routes. 3 trials x 30 s (+6 s warm-up); caps 24/30/60 (vsync off) + 60 Hz vsync.
source "$(dirname "$0")/../common.sh"; cd "$G15_ROOT"
# Optional: pass scenario names to run a subset (e.g. resume): run_e1.sh e1_modular_interior ...
ALL="E1_House:e1_modular_exterior E1_House:e1_modular_interior E1_House_Blender:e1_blender_exterior E1_House_Blender:e1_blender_interior"
LIST=$ALL; if [ $# -gt 0 ]; then LIST=""; for a in $ALL; do for w in "$@"; do [ "${a##*:}" = "$w" ] && LIST="$LIST $a"; done; done; fi
for sc in $LIST; do
  scene=${sc%%:*}; scen=${sc##*:}
  python3 Tools/Benchmarks/bench.py --id "E1-$scen" --scene "$scene" --scenario "$scen" --trials 3 --duration 30 --warmup 6 --modes 24:0,30:0,60:0,60:1 || echo "FAILED $scen"
done
