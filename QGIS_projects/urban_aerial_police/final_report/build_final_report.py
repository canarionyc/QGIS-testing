"""Modular Markdown-to-PDF compiler supporting LaTeX-style `{{include: path/to/file.md}}`.

Fixes Windows Chromium subpixel kerning glitches (`Turism o` / `m aestra`) by:
  1. Using print-native Georgia (serif body) + Calibri (headings/tables) with
     `font-kerning: normal` and `text-rendering: geometricPrecision`.
  2. Avoiding `--disable-gpu` and passing `--font-render-hinting=none` to headless Edge.

Supports named `@page personal` for the pink-background / olive-text final page,
recursive `{{include: ...}}`, automatic image path rebasing, and inline SVG/JPG/PNG embedding.

Usage:
  C:\\Python312\\python.exe final_report\\build_final_report.py
"""

from __future__ import annotations

import base64
from pathlib import Path
import re
import subprocess
import sys

import markdown


REPORT_ROOT = Path(__file__).resolve().parent
MASTER_MD = REPORT_ROOT / "Informe_Final.md"
OUT_PDF = REPORT_ROOT / "Informe_Final_Policia_Aerea_del_Suelo.pdf"
SCRATCH_DIR = Path(
    r"C:\Users\tglla\.gemini\antigravity\brain\741fcb3b-4ee5-4184-b92a-4071d79e0136\scratch"
)
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BROWSER_PROF = SCRATCH_DIR / "edge_final_report_prof_v2"

INCLUDE_RE = re.compile(r"^\s*\{\{\s*include:\s*([^}\s]+)\s*\}\}\s*$", re.MULTILINE)
MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
HTML_IMG_RE = re.compile(r'(<img\s+[^>]*?src=")([^"]+)("[^>]*>)')

CSS = """
@page {
    size: A4 portrait;
    margin: 13mm 15mm 14mm 15mm;
}
@page personal {
    size: A4 portrait;
    margin: 0;
}
* {
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
body {
    font-family: "Georgia", "Cambria", "Times New Roman", serif;
    font-size: 9.2pt;
    line-height: 1.44;
    color: #1F2937;
    margin: 0;
    padding: 0;
    font-kerning: normal;
    text-rendering: geometricPrecision;
    font-feature-settings: "kern" 1, "liga" 1;
}
h1, h2, h3, th, .kicker, .card-head, .personal-badge {
    font-family: "Calibri", "Arial", sans-serif;
    font-kerning: normal;
    text-rendering: geometricPrecision;
}
.cover {
    padding: 12mm 6mm 8mm 6mm;
    border-top: 5px solid #1B365D;
    border-bottom: 2px solid #CBD5E1;
    margin-bottom: 8mm;
}
.cover .kicker {
    font-size: 9.5pt;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #0F766E;
    margin-bottom: 6px;
}
.cover h1 {
    font-size: 24pt;
    line-height: 1.15;
    color: #1B365D;
    border: none;
    margin: 0 0 6px 0;
    padding: 0;
}
.cover .subtitle {
    font-family: "Georgia", serif;
    font-size: 11pt;
    color: #475569;
    margin: 0 0 12px 0;
}
.cover .meta {
    font-family: "Calibri", sans-serif;
    font-size: 9.1pt;
    color: #334155;
    background: #F8FAFC;
    border-left: 3.5px solid #1B365D;
    padding: 9px 13px;
    line-height: 1.5;
}
.cover-strip {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin: 0 0 10px 0;
}
.cover-strip img {
    width: 100%;
    height: 36mm;
    object-fit: cover;
    margin: 0;
    border: 1px solid #CBD5E1;
    border-radius: 3px;
}
h1 {
    font-size: 15.5pt;
    color: #1B365D;
    margin: 0 0 6px 0;
    padding-bottom: 3px;
    border-bottom: 2px solid #1B365D;
    break-after: avoid;
    page-break-after: avoid;
}
h2 {
    font-size: 11.8pt;
    color: #1B365D;
    margin: 11px 0 5px 0;
    padding-bottom: 2px;
    border-bottom: 1px solid #CBD5E1;
    break-after: avoid;
    page-break-after: avoid;
}
h3 {
    font-size: 10.2pt;
    color: #0F766E;
    margin: 8px 0 3px 0;
    break-after: avoid;
    page-break-after: avoid;
}
p {
    margin: 0 0 6px 0;
}
ul, ol {
    margin: 3px 0 7px 0;
    padding-left: 18px;
}
li {
    margin-bottom: 2.5px;
}
blockquote {
    margin: 6px 0 8px 0;
    padding: 7px 11px;
    background: #F8FAFC;
    border-left: 3px solid #0F766E;
    color: #334155;
    font-size: 8.9pt;
}
code {
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.3pt;
    background: #F1F5F9;
    color: #0F172A;
    padding: 0.5px 3.5px;
    border-radius: 2.5px;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 9px 0;
    font-family: "Calibri", "Arial", sans-serif;
    font-size: 8.3pt;
    line-height: 1.32;
}
thead {
    display: table-header-group;
}
tr {
    break-inside: avoid;
    page-break-inside: avoid;
}
th {
    background: #1B365D;
    color: #FFFFFF;
    text-align: left;
    padding: 4.5px 6px;
    font-weight: 600;
    border: 1px solid #1B365D;
}
th code {
    background: rgba(255, 255, 255, 0.18);
    color: #FFFFFF;
}
td {
    padding: 4px 5.5px;
    border: 1px solid #CBD5E1;
    vertical-align: top;
}
tbody tr:nth-child(even) {
    background: #F8FAFC;
}
.card-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 9px;
    margin: 8px 0;
    break-inside: avoid;
    page-break-inside: avoid;
}
.case-card {
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    overflow: hidden;
    background: #FFFFFF;
}
.card-head {
    color: #FFFFFF;
    font-weight: 700;
    font-size: 9pt;
    padding: 5px 8px;
}
.risk-high { background: #B91C1C; }
.risk-med  { background: #B45309; }
.risk-teal { background: #0F766E; }
.case-card img {
    width: 100%;
    height: 49mm;
    object-fit: cover;
    margin: 0;
    border: none;
    border-radius: 0;
    display: block;
}
.mini-pair {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 2px;
    background: #E2E8F0;
}
.mini-pair img {
    height: 49mm;
    width: 100%;
    object-fit: cover;
}
.card-body {
    padding: 6px 8px;
    font-family: "Calibri", "Arial", sans-serif;
    font-size: 8.3pt;
    line-height: 1.36;
}
.glossary-compact table {
    font-size: 7.3pt;
    line-height: 1.20;
    margin: 3px 0;
}
.glossary-compact td, .glossary-compact th {
    padding: 2.1px 4.5px;
}
.annex-compact {
    font-size: 8.1pt;
    line-height: 1.25;
}
.annex-compact h2 {
    margin: 5px 0 2.5px 0;
    font-size: 10.2pt;
}
.annex-compact p {
    margin: 0 0 4px 0;
}
.annex-compact blockquote {
    margin: 4px 0 5px 0;
    padding: 5px 9px;
    font-size: 8.1pt;
}
.annex-compact table {
    font-size: 7.4pt;
    line-height: 1.20;
    margin: 3px 0 5px 0;
}
.annex-compact td, .annex-compact th {
    padding: 2.2px 4px;
}
.annex-compact ul, .annex-compact ol {
    margin: 2px 0 4px 0;
}
.annex-compact li {
    margin-bottom: 1.2px;
}
.annex-compact img.svg-fig {
    max-height: 47mm;
}
.web-callout {
    background: #EFF6FF;
    border: 1px solid #93C5FD;
    border-left: 4px solid #1D4ED8;
    border-radius: 3px;
    padding: 8px 12px;
    margin: 8px 0;
    font-family: "Calibri", sans-serif;
    font-size: 8.9pt;
}
img {
    max-width: 100%;
    max-height: 120mm;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    margin: 4px auto 4px auto;
    border: 1px solid #D0D7DE;
    border-radius: 2px;
}
img.svg-fig {
    border: none;
    max-height: 150mm;
}
p em:only-child {
    display: block;
    text-align: center;
    font-family: "Calibri", sans-serif;
    font-size: 8.2pt;
    color: #475569;
    margin-bottom: 6px;
}
.page-break {
    page-break-before: always;
    break-before: page;
    height: 0;
    margin: 0;
    padding: 0;
}
a {
    color: #1D4ED8;
    text-decoration: none;
}

/* Dedicated final page: Soft pink background + Olive typography */
.personal-page {
    page: personal;
    break-before: page;
    page-break-before: always;
    background-color: #FCE7F3;
    color: #4B5D2A;
    min-height: 297mm;
    width: 210mm;
    padding: 22mm 20mm 20mm 20mm;
}
.personal-badge {
    display: inline-block;
    background: #4B5D2A;
    color: #FCE7F3;
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 10px;
    border-radius: 3px;
    margin-bottom: 10px;
}
.personal-title {
    color: #3F4F21;
    border-bottom: 2.5px solid #556B2F;
    font-size: 20pt;
    margin: 0 0 12px 0;
    padding-bottom: 6px;
}
.personal-lead {
    color: #4B5D2A;
    font-size: 10pt;
    line-height: 1.55;
    margin-bottom: 14px;
}
.personal-box {
    background: rgba(255, 255, 255, 0.55);
    border: 1.5px solid #6B7F3E;
    border-left: 5px solid #4B5D2A;
    border-radius: 4px;
    padding: 12px 16px;
    margin-bottom: 16px;
}
.personal-box h3 {
    color: #3F4F21;
    margin: 0 0 8px 0;
    font-size: 11pt;
}
.personal-box li {
    color: #4B5D2A;
    margin-bottom: 6px;
    font-size: 9.5pt;
}
.personal-notes-area {
    border: 1.5px dashed #6B7F3E;
    border-radius: 4px;
    min-height: 115mm;
    padding: 14px;
    background: rgba(255, 255, 255, 0.35);
    color: #556B2F;
    font-size: 9.2pt;
}
.personal-notes-area code {
    background: rgba(75, 93, 42, 0.12);
    color: #3F4F21;
}
"""


def rebase_images(md_text: str, source_dir: Path) -> str:
    """Resolve both Markdown and HTML <img> relative paths to absolute POSIX paths."""
    def repl_md(m: re.Match) -> str:
        alt, raw_src = m.group(1), m.group(2).strip()
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = Path(raw_src)
        if not p.is_absolute():
            p = (source_dir / p).resolve()
        return f"![{alt}]({p.as_posix()})"

    def repl_html(m: re.Match) -> str:
        pre, raw_src, post = m.group(1), m.group(2).strip(), m.group(3)
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = Path(raw_src)
        if not p.is_absolute():
            p = (source_dir / p).resolve()
        return f"{pre}{p.as_posix()}{post}"

    out = MD_IMG_RE.sub(repl_md, md_text)
    out = HTML_IMG_RE.sub(repl_html, out)
    return out


def expand_includes(md_path: Path, seen: set[Path] | None = None) -> str:
    resolved = md_path.resolve()
    seen = set(seen or set())
    if resolved in seen:
        raise RuntimeError(f"Circular include detected: {resolved}")
    seen.add(resolved)

    text = resolved.read_text(encoding="utf-8")
    text = rebase_images(text, resolved.parent)

    def repl(match: re.Match) -> str:
        rel = match.group(1).strip()
        target = (resolved.parent / rel).resolve()
        if not target.exists():
            raise FileNotFoundError(f"Included Markdown file not found: {target} (from {resolved})")
        return expand_includes(target, seen)

    return INCLUDE_RE.sub(repl, text)


def embed_images_base64(html_text: str) -> str:
    pattern = re.compile(r'<img\s+([^>]*?)src="([^"]+)"([^>]*)>')

    def repl(match: re.Match) -> str:
        pre, src, post = match.group(1), match.group(2), match.group(3)
        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)
        img_path = Path(src)
        if not img_path.exists():
            raise FileNotFoundError(f"Image not found while embedding: {img_path}")
        ext = img_path.suffix.lower()
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/svg+xml" if ext == ".svg" else "image/png")
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        cls_add = 'class="svg-fig" ' if ext == ".svg" and "class=" not in (pre + post) else ""
        return f'<img {cls_add}{pre}src="data:{mime};base64,{b64}"{post}>'

    return pattern.sub(repl, html_text)


def main() -> int:
    expanded_md = expand_includes(MASTER_MD)
    expanded_md = expanded_md.replace("<!-- pagebreak -->", '\n<div class="page-break"></div>\n')

    assembled_md = REPORT_ROOT / "_assembled_Informe_Final.md"
    assembled_md.write_text(expanded_md, encoding="utf-8")

    body_html = markdown.markdown(expanded_md, extensions=["tables", "fenced_code", "md_in_html"])
    body_html = embed_images_base64(body_html)

    full_html = (
        "<!DOCTYPE html>\n"
        '<html lang="es">\n<head>\n'
        '<meta charset="utf-8">\n'
        "<title>Policía Aérea del Suelo — Informe Final</title>\n"
        f"<style>{CSS}</style>\n"
        "</head>\n<body>\n"
        f"{body_html}\n"
        "</body>\n</html>\n"
    )

    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    html_path = SCRATCH_DIR / "Informe_Final_Policia_Aerea_del_Suelo.html"
    html_path.write_text(full_html, encoding="utf-8")

    browser_exe = EDGE_EXE if EDGE_EXE.exists() else CHROME_EXE
    BROWSER_PROF.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(browser_exe),
        "--headless=new",
        "--font-render-hinting=none",
        "--no-first-run",
        "--disable-extensions",
        f"--user-data-dir={BROWSER_PROF}",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        raise RuntimeError(f"PDF build failed (rc={res.returncode}): {res.stderr}")

    print(f"OK assembled MD: {assembled_md}")
    print(f"OK final PDF:    {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
