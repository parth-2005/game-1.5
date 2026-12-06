#!/usr/bin/env bash
# Isolated Python 3.11 + CUDA-12 PyTorch environment for Stable Fast 3D (host Python 3.14 / CUDA 13.5 untouched). TIME-BOX: 55 min (owner direction), then document the blocker.
set -uo pipefail
export UV_HTTP_TIMEOUT=900 UV_CONCURRENT_DOWNLOADS=4; cd "$(dirname "$0")/../.."; V=Tools/ai/venv_sf3d; SF=Tools/ai/models/stable-fast-3d; UV=${UV:-$HOME/.local/bin/uv}; t0=$(date +%s)
step() { echo "[$(( ($(date +%s)-t0)/60 )) min] $*"; }
if ! $V/bin/python -c "import torch" 2>/dev/null; then   # resumable: skip env + torch when already installed
step "install uv-managed python 3.11 (user-level, isolated)"; $UV python install 3.11 || exit 10
step "create venv (python 3.11)";            $UV venv --clear --python 3.11 $V || exit 11
step "install torch cu126";                  $UV pip install --python $V/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cu126 || exit 12
fi
step "install sf3d requirements (no rembg)"; grep -v -i rembg $SF/requirements.txt | grep -v '^\./' > /tmp/sf3d_req.txt; $UV pip install --python $V/bin/python -r /tmp/sf3d_req.txt scikit-image scipy opencv-python-headless pillow safetensors setuptools wheel ninja || exit 13
step "build uv_unwrapper (CPU)";             USE_CUDA=0 $UV pip install --python $V/bin/python --no-build-isolation $SF/uv_unwrapper || exit 14
step "build texture_baker (CPU)";            USE_CUDA=0 $UV pip install --python $V/bin/python --no-build-isolation $SF/texture_baker || exit 15
step "import test";                          $V/bin/python -c "import torch,sf3d;print('torch',torch.__version__,'cuda',torch.cuda.is_available())" || exit 16
step "DONE"
