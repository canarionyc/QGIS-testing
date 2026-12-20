# Reproducible runner for Stage 2 CV (DINOv2/DINOv3 + SAM 2.1 on RTX 5070)
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1 -ProbThreshold 0.70
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1 -DinoModel "facebook/dinov3-vitl16-pretrain-sat493m"

param(
    [string]$Aoi = "el_fraile",
    [string]$ConfigPath = "$PSScriptRoot\config.yaml",
    [string]$DinoModel = "",
    [string]$Sam2Model = "",
    [double]$ProbThreshold = -1,
    [switch]$SkipSam2
)

$ErrorActionPreference = "Stop"
$py = "C:\Python312\python.exe"
$script = Join-Path $PSScriptRoot "src\detect_unmapped_buildings.py"
$logFile = Join-Path $PSScriptRoot "stage2_run.log"

if (-not (Test-Path $py)) {
    throw "Global Python 3.12 not found at $py"
}

$argsList = @(
    $script,
    "--config", $ConfigPath,
    "--aoi", $Aoi
)

if ($DinoModel -ne "") {
    $argsList += @("--dino-model", $DinoModel)
}
if ($Sam2Model -ne "") {
    $argsList += @("--sam2-model", $Sam2Model)
}
if ($ProbThreshold -ge 0) {
    $argsList += @("--prob-threshold", "$ProbThreshold")
}
if ($SkipSam2) {
    $argsList += "--skip-sam2"
}

Write-Host "Running Stage 2 CV:"
Write-Host "  $py $($argsList -join ' ')"
Write-Host "  Log: $logFile"

# PowerShell 5.1 treats native stderr warnings (e.g. HF Hub notice) as terminating
# errors under $ErrorActionPreference = "Stop" when redirected with 2>&1.
# Relax briefly and check $LASTEXITCODE explicitly.
$env:PYTHONUNBUFFERED = "1"
$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py @argsList 2>&1 | Tee-Object -FilePath $logFile
$exitCode = $LASTEXITCODE
$ErrorActionPreference = $prevEAP
if ($exitCode -ne 0) {
    throw "Stage 2 CV failed with exit code $exitCode. See $logFile"
}

Write-Host "`nStage 2 CV completed successfully."
