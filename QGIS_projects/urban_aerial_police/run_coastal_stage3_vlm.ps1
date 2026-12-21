# Reproducible runner for Stage 3 Gemini VLM on the Tenerife Coastal Corridor.
# Loads GEMINI_API_KEY from Windows User environment if missing in current shell.
# Never prints or echoes GEMINI_API_KEY.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\run_coastal_stage3_vlm.ps1 -Subset enp
#   powershell -ExecutionPolicy Bypass -File .\run_coastal_stage3_vlm.ps1 -Subset all -Workers 8

param(
    [ValidateSet("enp", "all")]
    [string]$Subset = "enp",
    [string]$Model = "gemini-3.5-flash-lite",
    [int]$Workers = 6,
    [string]$Codmun = "",
    [switch]$RebuildCards,
    [switch]$NoCache
)

$ErrorActionPreference = "Stop"
$py = "C:\Python312\python.exe"
$script = Join-Path $PSScriptRoot "src\coastal_stage3_vlm.py"
$logFile = Join-Path $PSScriptRoot "coastal_corridor\stage3_gemini_${Subset}_run.log"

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

$argsList = @($script, "--subset", $Subset, "--model", $Model, "--workers", "$Workers")
if ($Codmun -ne "") { $argsList += @("--codmun", $Codmun) }
if ($RebuildCards) { $argsList += @("--rebuild-cards") }
if ($NoCache) { $argsList += @("--no-cache") }

Write-Host "Running Coastal Stage 3 VLM (subset=$Subset, model=$Model, workers=$Workers):"
Write-Host "  Log: $logFile"

$env:PYTHONUNBUFFERED = "1"
$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $py @argsList 2>&1 | Tee-Object -FilePath $logFile
$exitCode = $LASTEXITCODE
$ErrorActionPreference = $prevEAP
if ($exitCode -ne 0) {
    throw "Coastal Stage 3 VLM failed with exit code $exitCode. See $logFile"
}

Write-Host "`nCoastal Stage 3 VLM completed successfully."
