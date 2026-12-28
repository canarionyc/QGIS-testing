# Build helper for latex-new-project (Windows PowerShell 5.1 & pwsh 7+)
# Usage:
#   .\build.ps1                    # Default: LuaLaTeX Tagged PDF/UA-2
#   .\build.ps1 pdf                # LuaLaTeX Tagged PDF/UA-2
#   .\build.ps1 xelatex            # XeLaTeX PDF
#   .\build.ps1 only sections/section02.tex [-Engine lualatex|xelatex]
#                                  # Master + single section via \includeonly
#   .\build.ps1 section sections/section01.tex [-Engine lualatex|xelatex]
#   .\build.ps1 html               # HTML5 + MathML via make4ht
#   .\build.ps1 pandoc             # Single-file embedded HTML5 + MathML via pandoc
#   .\build.ps1 all                # Run pdf, html, and pandoc
#   .\build.ps1 clean              # Remove generated build and HTML outputs

param(
    [Parameter(Position = 0)]
    [ValidateSet('pdf', 'xelatex', 'only', 'section', 'html', 'make4ht', 'pandoc', 'all', 'clean')]
    [string]$Target = 'pdf',

    [Parameter(Position = 1)]
    [string]$SectionPath = '',

    [ValidateSet('lualatex', 'xelatex')]
    [string]$Engine = 'lualatex'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location -LiteralPath $ProjectRoot

try {
    function Ensure-BuildSubdirs {
        $buildSec = Join-Path $ProjectRoot 'build\sections'
        if ((Test-Path -LiteralPath (Join-Path $ProjectRoot 'sections')) -and -not (Test-Path -LiteralPath $buildSec)) {
            New-Item -ItemType Directory -Force -Path $buildSec | Out-Null
        }
    }

    function Clear-OnlyFile {
        $onlyFile = Join-Path $ProjectRoot 'build\only.tex'
        if (Test-Path -LiteralPath $onlyFile) {
            Remove-Item -LiteralPath $onlyFile -Force
        }
    }

    function Test-AndClearWasOnly {
        $marker = Join-Path $ProjectRoot 'build\.was-only'
        if (Test-Path -LiteralPath $marker) {
            Remove-Item -LiteralPath $marker -Force
            return $true
        }
        return $false
    }

    function Sync-EngineCache([string]$ActiveEngine) {
        # LuaLaTeX Tagged PDF writes tagpdf counters into .aux files that XeLaTeX cannot read
        $engFile = Join-Path $ProjectRoot 'build\.last-engine'
        if (Test-Path -LiteralPath $engFile) {
            $prev = (Get-Content -LiteralPath $engFile -Raw).Trim()
            if ($prev -ne $ActiveEngine) {
                Write-Host "==> Engine changed ($prev -> $ActiveEngine); clearing build aux cache..."
                & latexmk -C | Out-Null
                if (Test-Path -LiteralPath 'build\sections') {
                    Remove-Item -LiteralPath 'build\sections' -Recurse -Force
                }
            }
        }
        Ensure-BuildSubdirs
        Set-Content -LiteralPath $engFile -Value $ActiveEngine -Encoding ascii
    }

    function Invoke-PdfBuild {
        Sync-EngineCache 'lualatex'
        Clear-OnlyFile
        $forceFull = Test-AndClearWasOnly
        Write-Host '==> Building Tagged PDF/UA-2 (LuaLaTeX)...'
        if ($forceFull) {
            & latexmk -g
        } else {
            & latexmk
        }
        if ($LASTEXITCODE -ne 0) { throw "latexmk (lualatex) failed with exit code $LASTEXITCODE" }
    }

    function Invoke-XeLatexBuild {
        Sync-EngineCache 'xelatex'
        Clear-OnlyFile
        $forceFull = Test-AndClearWasOnly
        Write-Host '==> Building PDF (XeLaTeX)...'
        if ($forceFull) {
            & latexmk -g -xelatex
        } else {
            & latexmk -xelatex
        }
        if ($LASTEXITCODE -ne 0) { throw "latexmk (xelatex) failed with exit code $LASTEXITCODE" }
    }

    function Invoke-OnlyBuild {
        if ([string]::IsNullOrWhiteSpace($SectionPath)) {
            if ($Engine -eq 'xelatex') { Invoke-XeLatexBuild } else { Invoke-PdfBuild }
            return
        }

        # Normalize absolute or relative path to forward-slash path relative to project root
        $fullRoot = [System.IO.Path]::GetFullPath($ProjectRoot).TrimEnd('\', '/')
        if ([System.IO.Path]::IsPathRooted($SectionPath)) {
            $fullCandidate = [System.IO.Path]::GetFullPath($SectionPath)
        } else {
            $fullCandidate = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $SectionPath))
        }

        if (-not $fullCandidate.StartsWith($fullRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Target file is outside project root: $SectionPath"
        }

        $rel = $fullCandidate.Substring($fullRoot.Length).TrimStart('\', '/').Replace('\', '/')
        $relNoExt = $rel -replace '\.tex$', ''

        if ([string]::IsNullOrWhiteSpace($relNoExt) -or $relNoExt -ieq 'master') {
            if ($Engine -eq 'xelatex') { Invoke-XeLatexBuild } else { Invoke-PdfBuild }
            return
        }

        $targetTex = Join-Path $ProjectRoot ($relNoExt + '.tex')
        if (-not (Test-Path -LiteralPath $targetTex)) {
            throw "Section file not found: $relNoExt.tex"
        }

        Sync-EngineCache $Engine
        $auxParent = Split-Path -Parent (Join-Path (Join-Path $ProjectRoot 'build') $relNoExt)
        if (-not (Test-Path -LiteralPath $auxParent)) {
            New-Item -ItemType Directory -Force -Path $auxParent | Out-Null
        }

        # Initialize aux files for skipped chapters if master has never been built
        $masterAux = Join-Path $ProjectRoot 'build\master.aux'
        if (-not (Test-Path -LiteralPath $masterAux)) {
            Write-Host '==> build/master.aux missing; running initial full build first...'
            if ($Engine -eq 'xelatex') { Invoke-XeLatexBuild } else { Invoke-PdfBuild }
        }

        Write-Host "==> Building master.tex with \includeonly{$relNoExt} ($Engine)..."
        $onlyFile = Join-Path $ProjectRoot 'build\only.tex'
        $marker = Join-Path $ProjectRoot 'build\.was-only'
        Set-Content -LiteralPath $onlyFile -Value "\def\OnlySection{$relNoExt}" -Encoding ascii
        Set-Content -LiteralPath $marker -Value $relNoExt -Encoding ascii
        try {
            if ($Engine -eq 'xelatex') {
                & latexmk -g -xelatex 'master.tex'
            } else {
                & latexmk -g 'master.tex'
            }
            if ($LASTEXITCODE -ne 0) { throw "latexmk selective build failed with exit code $LASTEXITCODE" }
        }
        finally {
            Clear-OnlyFile
        }

        # Mirror master.pdf to <sectionDir>/build/<name>.pdf so View PDF works from the section tab
        $masterPdf = Join-Path $ProjectRoot 'build\master.pdf'
        $secDir = Split-Path -Parent $targetTex
        $secBuildDir = Join-Path $secDir 'build'
        $secBase = [System.IO.Path]::GetFileNameWithoutExtension($targetTex)
        if (Test-Path -LiteralPath $masterPdf) {
            New-Item -ItemType Directory -Force -Path $secBuildDir | Out-Null
            Copy-Item -LiteralPath $masterPdf -Destination (Join-Path $secBuildDir ($secBase + '.pdf')) -Force
            Write-Host "==> Updated $masterPdf and $secBuildDir\$secBase.pdf"
        }
    }

    function Invoke-SectionBuild {
        if ([string]::IsNullOrWhiteSpace($SectionPath)) {
            throw 'Provide a section path, e.g.: .\build.ps1 section sections/section01.tex'
        }
        Write-Host "==> Building standalone section $SectionPath ($Engine)..."
        if ($Engine -eq 'xelatex') {
            & latexmk -xelatex $SectionPath
        } else {
            & latexmk $SectionPath
        }
        if ($LASTEXITCODE -ne 0) { throw "latexmk section build failed with exit code $LASTEXITCODE" }
    }

    function Invoke-Make4htBuild {
        Write-Host '==> Building HTML5 + MathML (make4ht)...'
        $outDir = Join-Path $ProjectRoot 'html\make4ht'
        $tmpDir = Join-Path $outDir '_work'
        New-Item -ItemType Directory -Force -Path $outDir | Out-Null
        New-Item -ItemType Directory -Force -Path (Join-Path $tmpDir 'sections') | Out-Null

        # Run make4ht from project root so relative subfile/figure/bib paths resolve cleanly
        & make4ht -a info -e 'html/make4ht.mk4' -c 'html/make4ht.cfg' -d 'html/make4ht' -B 'html/make4ht/_work' 'master.tex' 'mathml,fn-in'
        if ($LASTEXITCODE -ne 0) { throw "make4ht failed with exit code $LASTEXITCODE" }

        # Ensure responsive stylesheet and SVG figures are available relative to master.html
        Copy-Item -LiteralPath 'html\liquid.css' -Destination (Join-Path $outDir 'liquid.css') -Force
        $htmlFile = Join-Path $outDir 'master.html'
        if (Test-Path -LiteralPath $htmlFile) {
            $htmlContent = Get-Content -LiteralPath $htmlFile -Raw
            if ($htmlContent -match 'figures/diagram01\.svg') {
                $figOut = Join-Path $outDir 'figures'
                New-Item -ItemType Directory -Force -Path $figOut | Out-Null
                Copy-Item -Path 'figures\*.svg' -Destination $figOut -Force
            }
        }
        if (Test-Path -LiteralPath 'figures') {
            $svgs = Get-ChildItem -LiteralPath 'figures' -Filter '*.svg'
            foreach ($svg in $svgs) {
                $directTarget = Join-Path $outDir $svg.Name
                $nestedTarget = Join-Path (Join-Path $outDir 'figures') $svg.Name
                if (-not (Test-Path -LiteralPath $directTarget) -and -not (Test-Path -LiteralPath $nestedTarget)) {
                    $figOut = Join-Path $outDir 'figures'
                    New-Item -ItemType Directory -Force -Path $figOut | Out-Null
                    Copy-Item -LiteralPath $svg.FullName -Destination $nestedTarget -Force
                }
            }
        }
        Write-Host "==> Output: $htmlFile"
    }

    function Invoke-PandocBuild {
        Write-Host '==> Building self-contained HTML5 + MathML (Pandoc)...'
        $outDir = Join-Path $ProjectRoot 'html\pandoc'
        New-Item -ItemType Directory -Force -Path $outDir | Out-Null
        $outFile = 'html/pandoc/master.html'

        # Pandoc 3.7 expands \subfile{...} natively but ignores \subfileinclude{...}
        $masterSrc = Get-Content -LiteralPath 'master.tex' -Raw
        $pandocSrc = $masterSrc -replace '\\subfileinclude\{', '\subfile{'

        $pandocSrc | & pandoc `
            --from=latex `
            --to=html5 `
            --standalone `
            --embed-resources `
            --toc `
            --number-sections `
            --mathml `
            --citeproc `
            --bibliography='bib/references.bib' `
            --resource-path='.;figures' `
            --default-image-extension=svg `
            --css='html/liquid.css' `
            -o $outFile
        if ($LASTEXITCODE -ne 0) { throw "pandoc failed with exit code $LASTEXITCODE" }
        Write-Host "==> Output: $(Join-Path $ProjectRoot 'html\pandoc\master.html')"
    }

    function Invoke-Clean {
        Write-Host '==> Cleaning build and HTML output directories...'
        & latexmk -C
        if (Test-Path -LiteralPath 'build\sections') {
            Remove-Item -LiteralPath 'build\sections' -Recurse -Force
        }
        if (Test-Path -LiteralPath 'sections\build') {
            Remove-Item -LiteralPath 'sections\build' -Recurse -Force
        }
        if (Test-Path -LiteralPath 'html\make4ht') {
            Remove-Item -LiteralPath 'html\make4ht' -Recurse -Force
        }
        if (Test-Path -LiteralPath 'html\pandoc') {
            Remove-Item -LiteralPath 'html\pandoc' -Recurse -Force
        }
        # Clean any stray TeX4ht sidecar artifacts left in root
        $strayPatterns = @('master.4ct','master.4tc','master.aux','master.bbl','master.bcf','master.blg','master.css','master.dvi','master.html','master.idv','master.lg','master.log','master.run.xml','master.tmp','master.toc','master.xref')
        foreach ($pat in $strayPatterns) {
            if (Test-Path -LiteralPath $pat) {
                Remove-Item -LiteralPath $pat -Force
            }
        }
    }

    switch ($Target) {
        'pdf'     { Invoke-PdfBuild }
        'xelatex' { Invoke-XeLatexBuild }
        'only'    { Invoke-OnlyBuild }
        'section' { Invoke-SectionBuild }
        'html'    { Invoke-Make4htBuild }
        'make4ht' { Invoke-Make4htBuild }
        'pandoc'  { Invoke-PandocBuild }
        'all'     {
            Invoke-PdfBuild
            Invoke-Make4htBuild
            Invoke-PandocBuild
        }
        'clean'   { Invoke-Clean }
    }
}
finally {
    Pop-Location
}
