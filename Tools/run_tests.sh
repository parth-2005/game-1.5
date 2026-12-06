#!/usr/bin/env bash
# Usage: Tools/run_tests.sh [EditMode|PlayMode|all]  -> results in Logs/test_<mode>.xml; non-zero exit on failure.
source "$(dirname "$0")/common.sh"
MODE="${1:-all}"; rc=0
# Licensing gate first: a milestone cannot pass with unverified assets.
python3 "$G15_ROOT/Tools/Validation/check_licenses.py" || exit 3
run() {
  timeout "${G15_TIMEOUT:-1800}" "$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -runTests -testPlatform "$1" \
    -testResults "$G15_ROOT/Logs/test_$1.xml" -logFile "$G15_ROOT/Logs/test_$1.log" || rc=$?
  echo "$1 exit=$rc"; python3 - "$G15_ROOT/Logs/test_$1.xml" <<'PY'
import sys,xml.etree.ElementTree as E
r=E.parse(sys.argv[1]).getroot(); print({k:r.get(k) for k in ('total','passed','failed','skipped')})
PY
}
[ "$MODE" = all ] || [ "$MODE" = EditMode ] && run EditMode
[ "$MODE" = all ] || [ "$MODE" = PlayMode ] && run PlayMode
exit $rc
