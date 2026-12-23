"""Render the 4 Spanish ENP Markdown dossiers to clean standalone A4 PDFs.

Uses Python `markdown` with embedded base64 images and headless Chrome
(`--print-to-pdf`) to produce publication-grade PDFs without requiring
LaTeX or external network access.
"""

import base64
import pathlib
import re
import subprocess
import sys

import markdown

REPORT_DIR = pathlib.Path(
    r"c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\enp_44_reportajes"
)
PDF_DIR = REPORT_DIR / "pdf"
SCRATCH_DIR = pathlib.Path(
    r"C:\Users\tglla\.gemini\antigravity\brain\40b9900b-f42d-4c54-b6ac-7d9436fe0ad6\scratch"
)
EDGE_EXE = pathlib.Path(
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)
CHROME_EXE = pathlib.Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BROWSER_PROF = SCRATCH_DIR / "edge_pdf_prof"

REPORT_FILES = [
    "01_38001A00400128_Barranco_del_Infierno.md",
    "02_38001A00400123_Barranco_del_Infierno.md",
    "03_38001A01100074_Barranco_de_Erques.md",
    "04_38006A00200016_Montana_de_Guaza.md",
]

CSS = """
@page {
    size: A4 portrait;
    margin: 12mm 14mm 12mm 14mm;
}
* {
    box-sizing: border-box;
}
body {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 9.5pt;
    line-height: 1.45;
    color: #1F2937;
    margin: 0;
    padding: 0;
}
h1 {
    font-size: 16pt;
    color: #1B365D;
    margin: 0 0 3px 0;
    padding-bottom: 4px;
    border-bottom: 2px solid #1B365D;
}
h2 {
    font-size: 11pt;
    color: #1B365D;
    margin: 10px 0 5px 0;
    padding-bottom: 2px;
    border-bottom: 1px solid #CBD5E1;
    break-after: avoid;
    page-break-after: avoid;
}
h1 + h2 {
    font-size: 10.2pt;
    font-weight: 500;
    color: #475569;
    border-bottom: none;
    margin: 2px 0 6px 0;
    padding-bottom: 0;
}
.hero-3d {
    break-inside: avoid;
    page-break-inside: avoid;
    margin: 4px 0 8px 0;
    padding: 5px 6px;
    border: 1px solid #CBD5E1;
    border-radius: 3px;
    background: #FAFBFD;
    text-align: center;
}
.hero-3d img {
    max-width: 100%;
    max-height: 98mm;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    margin: 0 auto 4px auto;
    border: 1px solid #D0D7DE;
    border-radius: 2px;
}
.hero-3d p {
    font-size: 8.1pt;
    color: #475569;
    margin: 0;
    text-align: center;
}
h3 {
    font-size: 9.8pt;
    color: #334155;
    margin: 10px 0 4px 0;
    break-after: avoid;
    page-break-after: avoid;
}
p {
    margin: 0 0 6px 0;
}
ul {
    margin: 4px 0 8px 0;
    padding-left: 18px;
}
li {
    margin-bottom: 2px;
}
code {
    font-family: Consolas, "Segoe UI", monospace;
    font-size: 8.8pt;
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 2px;
    color: #0F172A;
}
a {
    color: #1D4ED8;
    text-decoration: none;
}
hr {
    border: none;
    border-top: 1px solid #E2E8F0;
    margin: 8px 0 10px 0;
}
.link-bar {
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 3px;
    padding: 5px 8px;
    font-size: 8.4pt;
    margin: 4px 0 10px 0;
    line-height: 1.5;
}
table {
    width: 100%;
    border-collapse: collapse;
    font-size: 8.7pt;
    margin: 6px 0 10px 0;
    break-inside: avoid;
    page-break-inside: avoid;
}
thead th {
    background: #1B365D;
    color: #FFFFFF;
    font-weight: 600;
    padding: 5px 6px;
    border: 1px solid #1B365D;
    text-align: left;
}
tbody td {
    padding: 4px 6px;
    border: 1px solid #CBD5E1;
    vertical-align: top;
}
tbody tr:nth-child(even) td {
    background: #F4F6F9;
}
.figure-block {
    break-inside: avoid;
    page-break-inside: avoid;
    margin: 6px 0 12px 0;
    padding: 6px;
    border: 1px solid #E2E8F0;
    border-radius: 3px;
    background: #FAFBFD;
}
.figure-block img {
    max-width: 100%;
    max-height: 108mm;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    margin: 4px auto 6px auto;
    border: 1px solid #D0D7DE;
    border-radius: 2px;
}
.figure-block p {
    font-size: 8.3pt;
    color: #475569;
    margin: 0;
    text-align: center;
}
.footer-note {
    font-size: 8pt;
    color: #64748B;
    margin-top: 8px;
}
"""


def embed_local_images(html_text: str, base_dir: pathlib.Path) -> str:
    """Replace local img/*.jpg src attributes with base64 data URIs."""
    pattern = re.compile(r'<img\s+([^>]*?)src="([^"]+)"([^>]*)>')

    def repl(match: re.Match) -> str:
        pre, src, post = match.group(1), match.group(2), match.group(3)
        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)
        img_path = (base_dir / src).resolve()
        if not img_path.exists():
            raise FileNotFoundError(f"Image not found: {img_path}")
        ext = img_path.suffix.lower()
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        return f'<img {pre}src="data:{mime};base64,{b64}"{post}>'

    return pattern.sub(repl, html_text)


def wrap_figures(html_text: str) -> str:
    """Wrap the top hero 3D figure and each H3 gallery figure (A-C) cleanly."""
    # Hero 3D image right after H1 + H2 subtitle on Page 1.
    hero_pattern = re.compile(
        r"(</h1>\s*<h2>.*?</h2>\s*)(<p><img[^>]+>(?:<br\s*/?>)?\s*.*?</p>)",
        re.DOTALL,
    )
    html_text = hero_pattern.sub(r'\1<div class="hero-3d">\2</div>', html_text, count=1)
    # Gallery subsections A, B, C (only when they include an <img>).
    pattern = re.compile(
        r"(<h3>[A-C]\..*?</h3>\s*<p><img[^>]+>(?:<br\s*/?>)?\s*.*?</p>)",
        re.DOTALL,
    )
    return pattern.sub(r'<div class="figure-block">\1</div>', html_text)


def md_to_html(md_path: pathlib.Path) -> str:
    raw = md_path.read_text(encoding="utf-8")
    # Remove relative link back to the Markdown index in standalone PDFs.
    raw = re.sub(r"\s*\|\s*\[Volver al índice\]\(Informe_4_Casos_EENNPP\.md\)", "", raw)
    # Mark the top external link bar so CSS styles it cleanly.
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("[Abrir en Google Earth 3D]"):
            link_html = markdown.markdown(line)
            # Strip outer <p>...</p>
            inner = re.sub(r"^<p>|</p>$", "", link_html.strip())
            lines[i] = f'<div class="link-bar">{inner}</div>'
            break
    processed = "\n".join(lines)
    body = markdown.markdown(processed, extensions=["tables"])
    body = embed_local_images(body, md_path.parent)
    body = wrap_figures(body)
    title = md_path.stem
    return (
        "<!DOCTYPE html>\n"
        '<html lang="es">\n<head>\n'
        '<meta charset="utf-8">\n'
        f"<title>{title}</title>\n"
        f"<style>{CSS}</style>\n"
        "</head>\n<body>\n"
        f"{body}\n"
        "</body>\n</html>\n"
    )


def render_pdf(html_path: pathlib.Path, pdf_path: pathlib.Path) -> None:
    browser_exe = EDGE_EXE if EDGE_EXE.exists() else CHROME_EXE
    BROWSER_PROF.mkdir(parents=True, exist_ok=True)
    file_url = html_path.resolve().as_uri()
    cmd = [
        str(browser_exe),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--disable-extensions",
        f"--user-data-dir={BROWSER_PROF}",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        file_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45, check=False)
    if res.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise RuntimeError(
            f"Browser PDF failed for {html_path.name} (rc={res.returncode}): {res.stderr}"
        )


def main() -> int:
    if not EDGE_EXE.exists() and not CHROME_EXE.exists():
        print(
            f"ERROR: Neither Edge ({EDGE_EXE}) nor Chrome ({CHROME_EXE}) found",
            file=sys.stderr,
        )
        return 1
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    for fname in REPORT_FILES:
        md_path = REPORT_DIR / fname
        if not md_path.exists():
            raise FileNotFoundError(f"Missing report: {md_path}")
        html_text = md_to_html(md_path)
        html_path = SCRATCH_DIR / f"{md_path.stem}.html"
        html_path.write_text(html_text, encoding="utf-8")
        pdf_path = PDF_DIR / f"{md_path.stem}.pdf"
        render_pdf(html_path, pdf_path)
        print(f"OK: {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
