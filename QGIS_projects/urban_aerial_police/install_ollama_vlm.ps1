# Reproducible Ollama + local VLM setup script for Stage 3 (RTX 5070, 12 GB VRAM)
# Run in an Administrator PowerShell window. Does NOT run any VLM tests.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File "C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\install_ollama_vlm.ps1"
#   powershell -ExecutionPolicy Bypass -File "C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\install_ollama_vlm.ps1" -Models "gemma3:12b"
#   powershell -ExecutionPolicy Bypass -File "C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\install_ollama_vlm.ps1" -SkipPull

param(
    [string[]]$Models = @("gemma3:12b", "qwen2.5vl:7b"),
    [switch]$SkipPull
)

$ErrorActionPreference = "Stop"

function Resolve-OllamaExe {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) {
        return $cmd.Source
    }
    $defaultPath = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $defaultPath) {
        return $defaultPath
    }
    return $null
}

# 1. Install Ollama via winget if missing
Write-Host "[1/4] Checking Ollama installation..."
$ollamaExe = Resolve-OllamaExe
if (-not $ollamaExe) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "winget not found. Install Ollama manually from https://ollama.com/download/windows"
    }
    Write-Host "  Installing Ollama via winget..."
    & $winget.Source install --id Ollama.Ollama -e --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "winget install Ollama.Ollama failed with exit code $LASTEXITCODE"
    }
    # Refresh PATH from Machine + User scopes
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
    $ollamaExe = Resolve-OllamaExe
    if (-not $ollamaExe) {
        throw "Ollama installed, but ollama.exe was not found. Open a new shell and re-run."
    }
}
Write-Host "  Found: $ollamaExe"

# 2. Configure User-scope GPU tuning vars for RTX 5070 (12 GB VRAM) few-shot VLM inference
Write-Host "`n[2/4] Setting Ollama GPU tuning environment variables (User scope)..."
$envVars = @{
    "OLLAMA_FLASH_ATTENTION" = "1"
    "OLLAMA_KV_CACHE_TYPE"   = "q8_0"
    "OLLAMA_KEEP_ALIVE"      = "10m"
}
foreach ($kv in $envVars.GetEnumerator()) {
    [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, "User")
    Set-Item -Path ("Env:" + $kv.Key) -Value $kv.Value
    Write-Host ("  " + $kv.Key + "=" + $kv.Value)
}

# 3. Ensure local Ollama server is running
Write-Host "`n[3/4] Checking Ollama local server (127.0.0.1:11434)..."
function Test-OllamaReady {
    try {
        $null = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
        return $true
    } catch {
        return $false
    }
}

if (-not (Test-OllamaReady)) {
    Write-Host "  Starting 'ollama serve' in background..."
    Start-Process -FilePath $ollamaExe -ArgumentList "serve" -WindowStyle Hidden | Out-Null
    $ready = $false
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 1
        if (Test-OllamaReady) {
            $ready = $true
            break
        }
    }
    if (-not $ready) {
        throw "Ollama server did not respond on http://127.0.0.1:11434 within 20s."
    }
}
Write-Host "  Ollama server is ready."

# 4. Pull VLM models (skip with -SkipPull)
if ($SkipPull) {
    Write-Host "`n[4/4] -SkipPull specified; skipping model downloads."
} else {
    Write-Host "`n[4/4] Pulling VLM models: $($Models -join ', ')..."
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    foreach ($m in $Models) {
        Write-Host "`n  Pulling $m ..."
        & $ollamaExe pull $m
        if ($LASTEXITCODE -ne 0) {
            $ErrorActionPreference = $prevEAP
            throw "ollama pull $m failed with exit code $LASTEXITCODE"
        }
    }
    $ErrorActionPreference = $prevEAP
}

Write-Host "`nInstalled Ollama models:"
& $ollamaExe list
Write-Host "`nDone. No tests were executed. Restart Ollama tray app later if needed so it picks up the new env vars."
