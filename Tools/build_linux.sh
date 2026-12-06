#!/usr/bin/env bash
# Usage: Tools/build_linux.sh [release|dev]   -> Builds/Linux/Game15.x86_64 (release) or Builds/LinuxDev (dev)
source "$(dirname "$0")/common.sh"
MODE="${1:-release}"
METHOD=Game15.Editor.BuildTools.BuildLinuxRelease; [ "$MODE" = dev ] && METHOD=Game15.Editor.BuildTools.BuildLinuxDevelopment
timeout "${G15_TIMEOUT:-1800}" "$UNITY_BIN" -batchmode -projectPath "$G15_ROOT" -executeMethod "$METHOD" -logFile "$G15_ROOT/Logs/build_$MODE.log"
echo "build exit=$?"
