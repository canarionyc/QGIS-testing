# Global install script for Stage 2 CV (DINOv2/DINOv3 + SAM 2.1) on RTX 5070 (Blackwell / cu128)
# Targets system Python 3.12 explicitly so OSGeo4W Python is untouched.

$ErrorActionPreference = "Stop"
$py = "C:\Python312\python.exe"

if (-not (Test-Path $py)) {
    throw "Python 3.12 not found at $py"
}

Write-Host "Using interpreter: $py"
& $py --version

# 1. PyTorch + torchvision (CUDA 12.8 wheels)
# Note: fixed double-hyphen '--index-url' (not en-dash).
# Uses latest cu128 (2.11.0+cu128) instead of 2.7.0 for RTX 5070 (sm_120), numpy 2.5.1,
# and transformers 5.x compatibility.
Write-Host "`n[1/3] Installing PyTorch + torchvision (cu128)..."
& $py -m pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu128
if ($LASTEXITCODE -ne 0) {
    throw "PyTorch cu128 install failed with exit code $LASTEXITCODE"
}

# 2. Vision and raster packages
# transformers 5.x ships native DINOv3, DINOv2, and SAM 2.1 (Sam2Model) without
# needing MSVC C++ Build Tools on Windows (unlike compiling meta/sam2 from source).
# Already installed globally: geopandas, shapely, scikit-learn, opencv-python, pillow,
# pyyaml, tqdm, huggingface_hub.
Write-Host "`n[2/3] Installing transformers, timm, accelerate, safetensors, rasterio..."
& $py -m pip install --upgrade transformers timm accelerate safetensors rasterio
if ($LASTEXITCODE -ne 0) {
    throw "Vision/raster package install failed with exit code $LASTEXITCODE"
}

# 3. GPU + import verification smoke test
Write-Host "`n[3/3] Verifying CUDA RTX 5070 and imports..."
@'
import torch
import torchvision
import transformers
from transformers import AutoModel, Sam2Model
import timm
import accelerate
import safetensors
import rasterio
import geopandas
import sklearn
import cv2

print("torch:", torch.__version__, "| cuda_ver:", torch.version.cuda)
print("torchvision:", torchvision.__version__)
print("cuda_available:", torch.cuda.is_available())
if not torch.cuda.is_available():
    raise RuntimeError("CUDA is NOT available in PyTorch!")
print("device:", torch.cuda.get_device_name(0))
x = torch.randn(512, 512, device="cuda")
y = x @ x
print("cuda_matmul_ok:", tuple(y.shape), "mean=", round(float(y.mean().item()), 4))
print("transformers:", transformers.__version__, "| AutoModel & Sam2Model OK")
print("timm:", timm.__version__)
print("accelerate:", accelerate.__version__)
print("safetensors:", safetensors.__version__)
print("rasterio:", rasterio.__version__)
print("geopandas:", geopandas.__version__)
print("sklearn:", sklearn.__version__)
print("cv2:", cv2.__version__)
'@ | & $py -
if ($LASTEXITCODE -ne 0) {
    throw "Verification failed with exit code $LASTEXITCODE"
}

Write-Host "`nDone. All Stage 2 CV dependencies are installed globally."

# Optional (only needed for gated Meta DINOv3 weights such as facebook/dinov3-vitl16-pretrain-sat493m):
# 1. Accept the model license at https://huggingface.co/facebook/dinov3-vitl16-pretrain-sat493m
# 2. Run: C:\Python312\Scripts\hf.exe auth login

# Stage 3 local 4-bit quantization (allows Qwen/Qwen2.5-VL-7B-Instruct to fit in 12 GB VRAM):
& $py -m pip install -U bitsandbytes
if ($LASTEXITCODE -ne 0) {
    throw "bitsandbytes install failed with exit code $LASTEXITCODE"
}
