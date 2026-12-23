# Loads all Tenerife Coastal Corridor layers into local PostgreSQL/PostGIS
# Database: urban_aerial_police | Schema: tenerife_coast | CRS: EPSG:4083
# Uses %APPDATA%\postgresql\pgpass.conf (never prints or stores passwords).
#
# Usage (Admin PowerShell if postgresql-x64-18 is Stopped):
#   powershell -ExecutionPolicy Bypass -File .\load_coastal_to_postgis.ps1

param(
    [string]$DbHost = "localhost",
    [int]$DbPort = 5432,
    [string]$DbUser = "postgres",
    [string]$DbName = "urban_aerial_police",
    [string]$Schema = "tenerife_coast"
)

$ErrorActionPreference = "Stop"
$psql = "C:\OSGeo4W\bin\psql.exe"
$ogr2ogr = "C:\OSGeo4W\bin\ogr2ogr.exe"
$cdir = Join-Path $PSScriptRoot "coastal_corridor"
$enpShp = "H:\My Drive\Programming & GIS\GIS & Mapping\data\eennpp\eennpp.shp"
$sqlFile = Join-Path $cdir "postgis_queries.sql"

$svc = Get-Service -Name "postgresql-x64-18" -ErrorAction SilentlyContinue
if ($svc -and $svc.Status -ne "Running") {
    Write-Host "Service postgresql-x64-18 is $($svc.Status). Attempting to start..."
    try {
        Start-Service -Name "postgresql-x64-18" -ErrorAction Stop
        Start-Sleep -Seconds 2
        Write-Host "Started postgresql-x64-18."
    } catch {
        Write-Warning "Could not start postgresql-x64-18 (Administrator privileges required)."
        Write-Host "Run this command in an Administrator PowerShell:"
        Write-Host "  Start-Service postgresql-x64-18; powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`""
        exit 2
    }
}

$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"

# Check connectivity and create DB if missing
$dbExists = & $psql -h $DbHost -p $DbPort -U $DbUser -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DbName';" 2>&1
if ($LASTEXITCODE -ne 0) {
    $ErrorActionPreference = $prevEAP
    throw "Cannot connect to PostgreSQL at ${DbHost}:${DbPort} as $DbUser. Output: $dbExists"
}
if (("$dbExists").Trim() -ne "1") {
    Write-Host "Creating database $DbName ..."
    & $psql -h $DbHost -p $DbPort -U $DbUser -d postgres -c "CREATE DATABASE $DbName;"
    if ($LASTEXITCODE -ne 0) { throw "Failed to create database $DbName" }
}

& $psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -c "CREATE EXTENSION IF NOT EXISTS postgis; CREATE SCHEMA IF NOT EXISTS $Schema;"
if ($LASTEXITCODE -ne 0) { throw "Failed to enable PostGIS or create schema $Schema" }

$pgConn = "PG:host=$DbHost port=$DbPort dbname=$DbName user=$DbUser active_schema=$Schema"

$loads = @(
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage0_Audit.gpkg"); Layer = "coastal_zones_2500m"; Table = "coastal_zones"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage0_Audit.gpkg"); Layer = "cla_coastal_sr"; Table = "cla_coastal_sr"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage0_Audit.gpkg"); Layer = "sr_buildings_flagged"; Table = "catastro_sr_buildings"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage2_Candidates.gpkg"); Layer = "sam2_candidates_p90"; Table = "stage2_candidates_p90"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage2_Candidates.gpkg"); Layer = "pending_vlm_queue"; Table = "stage2_pending_vlm"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_Stage3_VLM.gpkg"); Layer = "vlm_gemini_enp_p90"; Table = "stage3_enp_vlm"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_AgriPool_Audit.gpkg"); Layer = "agri_with_pool_25m"; Table = "agri_pool_suspects"; Where = "" },
    @{ Src = (Join-Path $cdir "SouthTenerife_Coast_AgriPool_Audit.gpkg"); Layer = "agri_nearby_pools"; Table = "agri_nearby_pools"; Where = "" },
    @{ Src = (Join-Path $cdir "Canarias_VV_Tenerife.gpkg"); Layer = "vv_tenerife_all"; Table = "viviendas_vacacionales"; Where = "" },
    @{ Src = $enpShp; Layer = "eennpp"; Table = "eennpp_tenerife"; Where = "codigo LIKE 'T-%'" }
)

foreach ($item in $loads) {
    if (-not (Test-Path $item.Src)) {
        Write-Warning "Skipping missing source: $($item.Src)"
        continue
    }
    Write-Host "Loading $Schema.$($item.Table) from $($item.Layer) ..."
    $ogrArgs = @(
        "-f", "PostgreSQL", $pgConn, $item.Src, $item.Layer,
        "-nln", "$Schema.$($item.Table)",
        "-overwrite",
        "-lco", "GEOMETRY_NAME=geom",
        "-lco", "SPATIAL_INDEX=GIST",
        "-t_srs", "EPSG:4083",
        "-nlt", "PROMOTE_TO_MULTI"
    )
    if ($item.Where -ne "") { $ogrArgs += @("-where", $item.Where) }
    & $ogr2ogr @ogrArgs 2>&1
    if ($LASTEXITCODE -ne 0) {
        $ErrorActionPreference = $prevEAP
        throw "ogr2ogr failed loading $Schema.$($item.Table)"
    }
}

Write-Host "Creating PostGIS views from $sqlFile ..."
# Execute only DDL block before sample ad-hoc queries
$sqlText = Get-Content -Path $sqlFile -Raw -Encoding UTF8
$ddlOnly = ($sqlText -split "-- SAMPLE AD-HOC QUERIES")[0]
$tmpSql = [System.IO.Path]::GetTempFileName()
Set-Content -Path $tmpSql -Value $ddlOnly -Encoding UTF8
& $psql -v ON_ERROR_STOP=1 -h $DbHost -p $DbPort -U $DbUser -d $DbName -f $tmpSql
$ddlExit = $LASTEXITCODE
Remove-Item $tmpSql -Force -ErrorAction SilentlyContinue
if ($ddlExit -ne 0) {
    $ErrorActionPreference = $prevEAP
    throw "Failed creating PostGIS views."
}

Write-Host "`nRow counts in ${DbName}.${Schema}:"
& $psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -c "SELECT table_name, (xpath('/row/cnt/text()', query_to_xml(format('SELECT count(*) AS cnt FROM %I.%I', table_schema, table_name), false, true, '')))[1]::text::int AS row_count FROM information_schema.tables WHERE table_schema = '$Schema' AND table_type = 'BASE TABLE' ORDER BY table_name;"

$ErrorActionPreference = $prevEAP
Write-Host "`nPostGIS load complete."
