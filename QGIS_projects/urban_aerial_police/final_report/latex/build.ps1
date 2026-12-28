# Modular XeLaTeX build helper for final_report/latex (adapted from latex-south-tenerife-project)
# Usage (from final_report/latex/):
#   .\build.ps1                                   # Full XeLaTeX PDF (2 passes -> main.pdf & ../Informe_Final_Policia_Aerea_del_Suelo.pdf)
#   .\build.ps1 pdf                               # Same as default
#   .\build.ps1 only sections/01_introduccion.tex # Fast selective \includeonly build (1 pass -> main.pdf, sections/01_introduccion.pdf & ../Informe_Final_PARTIAL.pdf)
#   .\build.ps1 sync                              # Sync changed Markdown chapters -> sections/*.tex via ../build_final_report.py --tex-only
#   .\build.ps1 clean                             # Remove transient .aux/.log/.out/.toc/.synctex.gz files

param(
    [Parameter(Position = 0)]
    [ValidateSet('pdf', 'only', 'sync', 'clean')]
    [string]$Target = 'pdf',

    [Parameter(Position = 1)]
    [string]$SectionPath = ''
)

$ErrorActionPreference = 'Stop'
$LatexRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ReportRoot = Split-Path -Parent $LatexRoot
Push-Location -LiteralPath $LatexRoot

try {
    $IncludeOnlyFile = Join-Path $LatexRoot '_includeonly.tex'
    $FullOutPdf = Join-Path $ReportRoot 'Informe_Final_Policia_Aerea_del_Suelo.pdf'
    $PartialOutPdf = Join-Path $ReportRoot 'Informe_Final_PARTIAL.pdf'

    function Reset-IncludeOnly {
        Set-Content -LiteralPath $IncludeOnlyFile -Value '% Full build (no \includeonly restriction)' -Encoding utf8
    }

    function Invoke-XeLatex([int]$Passes = 2) {
        for ($i = 1; $i -le $Passes; $i++) {
            Write-Host "==> XeLaTeX pass $i / $Passes..."
            & xelatex -synctex=1 -interaction=nonstopmode -halt-on-error 'main.tex'
            if ($LASTEXITCODE -ne 0) {
                throw "xelatex pass $i failed with exit code $LASTEXITCODE"
            }
        }
    }

    function Invoke-FullPdf {
        Reset-IncludeOnly
        Invoke-XeLatex -Passes 2
        Copy-Item -LiteralPath (Join-Path $LatexRoot 'main.pdf') -Destination $FullOutPdf -Force
        Write-Host "==> Full PDF ready: $FullOutPdf"
    }

    function Invoke-OnlyBuild {
        if ([string]::IsNullOrWhiteSpace($SectionPath)) {
            Invoke-FullPdf
            return
        }

        $fullRoot = [System.IO.Path]::GetFullPath($LatexRoot).TrimEnd('\', '/')
        if ([System.IO.Path]::IsPathRooted($SectionPath)) {
            $fullCandidate = [System.IO.Path]::GetFullPath($SectionPath)
        } else {
            $fullCandidate = [System.IO.Path]::GetFullPath((Join-Path $LatexRoot $SectionPath))
        }

        if (-not $fullCandidate.StartsWith($fullRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Target file is outside latex root: $SectionPath"
        }

        $rel = $fullCandidate.Substring($fullRoot.Length).TrimStart('\', '/').Replace('\', '/')
        $relNoExt = $rel -replace '\.tex$', ''

        if ([string]::IsNullOrWhiteSpace($relNoExt) -or $relNoExt -ieq 'main') {
            Invoke-FullPdf
            return
        }

        $targetTex = Join-Path $LatexRoot ($relNoExt + '.tex')
        if (-not (Test-Path -LiteralPath $targetTex)) {
            throw "Section file not found: $relNoExt.tex"
        }

        # Ensure master .aux exists so skipped chapters keep valid page/section numbers
        if (-not (Test-Path -LiteralPath (Join-Path $LatexRoot 'main.aux'))) {
            Write-Host '==> main.aux missing; running initial full build first...'
            Invoke-FullPdf
        }

        Write-Host "==> Fast selective build via \includeonly{$relNoExt}..."
        Set-Content -LiteralPath $IncludeOnlyFile -Value "\includeonly{$relNoExt}" -Encoding utf8
        try {
            Invoke-XeLatex -Passes 1
        }
        finally {
            # Restore full-build default so direct xelatex main.tex is never accidentally partial
            Reset-IncludeOnly
        }

        $mainPdf = Join-Path $LatexRoot 'main.pdf'
        $mirrorPdf = Join-Path (Split-Path -Parent $targetTex) ([System.IO.Path]::GetFileNameWithoutExtension($targetTex) + '.pdf')
        Copy-Item -LiteralPath $mainPdf -Destination $mirrorPdf -Force
        Copy-Item -LiteralPath $mainPdf -Destination $PartialOutPdf -Force
        Write-Host "==> Partial PDF ready: $mirrorPdf (and $PartialOutPdf)"
    }

    function Invoke-SyncMd {
        $py = 'C:\Python312\python.exe'
        $builder = Join-Path $ReportRoot 'build_final_report.py'
        Write-Host "==> Syncing Markdown chapters -> sections/*.tex..."
        & $py $builder --tex-only
        if ($LASTEXITCODE -ne 0) { throw "build_final_report.py --tex-only failed (rc=$LASTEXITCODE)" }
    }

    function Invoke-Clean {
        Get-ChildItem -LiteralPath $LatexRoot -Recurse -Include '*.aux','*.log','*.out','*.toc','*.synctex.gz','*.fls','*.fdb_latexmk' |
            Remove-Item -Force -ErrorAction SilentlyContinue
        Write-Host '==> Cleaned transient LaTeX build files.'
    }

    switch ($Target) {
        'pdf'   { Invoke-FullPdf }
        'only'  { Invoke-OnlyBuild }
        'sync'  { Invoke-SyncMd }
        'clean' { Invoke-Clean }
    }
}
finally {
    Pop-Location
}
