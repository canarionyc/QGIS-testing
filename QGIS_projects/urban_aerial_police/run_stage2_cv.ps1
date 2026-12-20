# Reproducible runner for Stage 2 CV (DINOv2/DINOv3 + SAM 2.1 on RTX 5070)
# Each run writes uniquely named layers (dino_blobs_<RunTag>, sam2_<RunTag>) inside
# Stage2_Unmapped_Detections.gpkg so multiple thresholds coexist for side-by-side comparison.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1 -SweepPresets -ReuseProbTif
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1 -RunTag strict_p90 -ReuseProbTif -ProbThreshold 0.90
#   powershell -ExecutionPolicy Bypass -File .\run_stage2_cv.ps1 -DinoModel "facebook/dinov3-vitl16-pretrain-sat493m"

param(
    [string]$Aoi = "el_fraile",
    [string]$ConfigPath = "$PSScriptRoot\config.yaml",
    [string]$DinoModel = "",
    [string]$Sam2Model = "",
    [double]$ProbThreshold = -1,
    [double]$MinSam2Iou = -1,
    [double]$MinSolidity = -1,
    [double]$MinRectangularity = -1,
    [double]$MinArea = -1,
    [double]$MaxArea = -1,
    [string]$RunTag = "",
    [switch]$ReuseProbTif,
    [switch]$SweepPresets,
    [switch]$SkipSam2
)

$ErrorActionPreference = "Stop"
$py = "C:\Python312\python.exe"
$script = Join-Path $PSScriptRoot "src\detect_unmapped_buildings.py"
$logFile = Join-Path $PSScriptRoot "stage2_run.log"

if (-not (Test-Path $py)) {
    throw "Global Python 3.12 not found at $py"
}

function Invoke-Stage2Run {
    param([string[]]$ExtraArgs, [switch]$AppendLog)
    $env:PYTHONUNBUFFERED = "1"
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    if ($AppendLog) {
        & $py @ExtraArgs 2>&1 | Tee-Object -FilePath $logFile -Append
    } else {
        & $py @ExtraArgs 2>&1 | Tee-Object -FilePath $logFile
    }
    $exitCode = $LASTEXITCODE
    $ErrorActionPreference = $prevEAP
    if ($exitCode -ne 0) {
        throw "Stage 2 CV failed with exit code $exitCode. See $logFile"
    }
}

if ($SweepPresets) {
    $presets = @(
        @{ Tag = "strict_p90";   Prob = 0.90; Iou = 0.72; Sol = 0.68; Rect = 0.52; MinA = 15; MaxA = 800 },
        @{ Tag = "balanced_p80"; Prob = 0.80; Iou = 0.60; Sol = 0.55; Rect = 0.42; MinA = 12; MaxA = 1200 },
        @{ Tag = "loose_p65";    Prob = 0.65; Iou = 0.00; Sol = 0.00; Rect = 0.00; MinA = 12; MaxA = 1500 }
    )
    $first = $true
    foreach ($pr in $presets) {
        $argsList = @(
            $script,
            "--config", $ConfigPath,
            "--aoi", $Aoi,
            "--run-tag", $pr.Tag,
            "--prob-threshold", "$($pr.Prob)",
            "--min-sam2-iou", "$($pr.Iou)",
            "--min-solidity", "$($pr.Sol)",
            "--min-rectangularity", "$($pr.Rect)",
            "--min-area", "$($pr.MinA)",
            "--max-area", "$($pr.MaxA)"
        )
        if ($DinoModel -ne "") { $argsList += @("--dino-model", $DinoModel) }
        if ($Sam2Model -ne "") { $argsList += @("--sam2-model", $Sam2Model) }
        # First preset computes RoofProb only if -ReuseProbTif is not set; subsequent presets always reuse it.
        if ($ReuseProbTif -or (-not $first)) { $argsList += "--reuse-prob-tif" }
        if ($SkipSam2) { $argsList += "--skip-sam2" }

        Write-Host "`n>>> Preset: $($pr.Tag) (p=$($pr.Prob), iou=$($pr.Iou), sol=$($pr.Sol), rect=$($pr.Rect))"
        Invoke-Stage2Run -ExtraArgs $argsList -AppendLog:(-not $first)
        $first = $false
    }
    Write-Host "`nAll 3 presets completed successfully into Stage2_Unmapped_Detections.gpkg."
    exit 0
}

$argsList = @($script, "--config", $ConfigPath, "--aoi", $Aoi)
if ($DinoModel -ne "") { $argsList += @("--dino-model", $DinoModel) }
if ($Sam2Model -ne "") { $argsList += @("--sam2-model", $Sam2Model) }
if ($ProbThreshold -ge 0) { $argsList += @("--prob-threshold", "$ProbThreshold") }
if ($MinSam2Iou -ge 0) { $argsList += @("--min-sam2-iou", "$MinSam2Iou") }
if ($MinSolidity -ge 0) { $argsList += @("--min-solidity", "$MinSolidity") }
if ($MinRectangularity -ge 0) { $argsList += @("--min-rectangularity", "$MinRectangularity") }
if ($MinArea -ge 0) { $argsList += @("--min-area", "$MinArea") }
if ($MaxArea -ge 0) { $argsList += @("--max-area", "$MaxArea") }
if ($RunTag -ne "") { $argsList += @("--run-tag", $RunTag) }
if ($ReuseProbTif) { $argsList += "--reuse-prob-tif" }
if ($SkipSam2) { $argsList += "--skip-sam2" }

Write-Host "Running Stage 2 CV: $py $($argsList -join ' ')"
Invoke-Stage2Run -ExtraArgs $argsList
Write-Host "`nStage 2 CV completed successfully."
