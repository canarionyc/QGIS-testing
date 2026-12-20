# Reproducible runner for Stage 3 VLM false-positive killer
# Supports both local RTX 5070 VLM (Qwen2.5-VL-3B-Instruct, default) and Gemini API.
# Each backend writes its own cache JSONL and layer inside Stage3_VLM_Verified.gpkg.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\run_stage3_vlm.ps1 -Backend local -Limit 5
#   powershell -ExecutionPolicy Bypass -File .\run_stage3_vlm.ps1 -Backend local
#   powershell -ExecutionPolicy Bypass -File .\run_stage3_vlm.ps1 -Backend gemini -Limit 5
#   powershell -ExecutionPolicy Bypass -File .\run_stage3_vlm.ps1 -Backend gemini

param(
    [ValidateSet("local", "gemini")]
    [string]$Backend = "local",
    [string]$Aoi = "el_fraile",
    [string]$ConfigPath = "$PSScriptRoot\config.yaml",
    [string]$InputLayer = "",
    [string]$Model = "",
    [string]$RunTag = "",
    [string]$Ids = "",
    [switch]$RebuildCards,
    [switch]$LoadIn4Bit,
    [switch]$NoCache,
    [switch]$NoFewShot,
    [int]$Workers = 0,
    [int]$Limit = 0
)

$ErrorActionPreference = "Stop"
$py = "C:\Python312\python.exe"
$script = Join-Path $PSScriptRoot "src\vlm_audit_detections.py"
$logFile = Join-Path $PSScriptRoot "stage3_${Backend}_run.log"

if ($Backend -eq "gemini") {
    if (-not $env:GEMINI_API_KEY -and -not $env:GOOGLE_API_KEY) {
        $userKey = [Environment]::GetEnvironmentVariable("GEMINI_API_KEY", "User")
        if ($userKey) {
            $env:GEMINI_API_KEY = $userKey
        } else {
            $userGoogleKey = [Environment]::GetEnvironmentVariable("GOOGLE_API_KEY", "User")
            if ($userGoogleKey) {
                $env:GOOGLE_API_KEY = $userGoogleKey
            }
        }
    }
    if (-not $env:GEMINI_API_KEY -and -not $env:GOOGLE_API_KEY) {
        throw "GEMINI_API_KEY is not set in process or User environment."
    }
}

$argsList = @($script, "--config", $ConfigPath, "--aoi", $Aoi, "--backend", $Backend)
if ($InputLayer -ne "") { $argsList += @("--input-layer", $InputLayer) }
if ($Model -ne "") { $argsList += @("--model", $Model) }
if ($RunTag -ne "") { $argsList += @("--run-tag", $RunTag) }
if ($Ids -ne "") { $argsList += @("--ids", $Ids) }
if ($RebuildCards) { $argsList += @("--rebuild-cards") }
if ($LoadIn4Bit) { $argsList += @("--load-in-4bit") }
if ($NoCache) { $argsList += @("--no-cache") }
if ($NoFewShot) { $argsList += @("--no-few-shot") }
if ($Workers -gt 0) { $argsList += @("--workers", "$Workers") }
if ($Limit -gt 0) { $argsList += @("--limit", "$Limit") }

Write-Host "Running Stage 3 VLM Auditor ($Backend):"
Write-Host "  $py $($argsList -join ' ')"
Write-Host "  Log: $logFile"

$env:PYTHONUNBUFFERED = "1"
$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py @argsList 2>&1 | Tee-Object -FilePath $logFile
$exitCode = $LASTEXITCODE
$ErrorActionPreference = $prevEAP
if ($exitCode -ne 0) {
    throw "Stage 3 VLM ($Backend) failed with exit code $exitCode. See $logFile"
}

Write-Host "`nStage 3 VLM ($Backend) completed successfully."
