#!/usr/bin/env bash
# Shared settings for Game 1.5 tooling.
set -euo pipefail
G15_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UNITY_BIN="${UNITY_BIN:-$HOME/Unity/Hub/Editor/6000.6.12f1/Editor/Unity}"
mkdir -p "$G15_ROOT/Logs"
