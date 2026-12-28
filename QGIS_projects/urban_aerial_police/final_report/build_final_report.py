"""Modular Markdown -> Persistent LaTeX (`latex/main.tex` + `latex/sections/*.tex`) -> XeLaTeX PDF compiler.

Key design goals:
  1. Persistent, auditable `.tex` files under `final_report/latex/` (never deleted after compilation).
  2. Standard LaTeX `\\include{sections/...}` + `\\includeonly{...}` for fast partial recompilations
     preserving page numbers, TOC, and cross-references from cached per-chapter `.aux` files.
  3. Incremental Markdown -> LaTeX conversion via Pandoc (skips unchanged `.md` chapters unless `--force`).
  4. Strict Cadastral Reference (REFCAT) primary identification across all cards and tables.

Usage:
  # Full build (incremental pandoc + 2 XeLaTeX passes -> Informe_Final_Policia_Aerea_del_Suelo.pdf)
  C:\\Python312\\python.exe final_report\\build_final_report.py

  # Fast partial build of specific chapters (1 XeLaTeX pass -> final_report\\Informe_Final_PARTIAL.pdf)
  C:\\Python312\\python.exe final_report\\build_final_report.py --only 00_hallazgos,03_piloto_el_fraile

  # Regenerate persistent .tex files only (for direct editing/inspection in TeXstudio / VS Code)
  C:\\Python312\\python.exe final_report\\build_final_report.py --tex-only

  # List available section keys for --only
  C:\\Python312\\python.exe final_report\\build_final_report.py --list
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys


REPORT_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = REPORT_ROOT.parent
LATEX_DIR = REPORT_ROOT / "latex"
SECTIONS_DIR = LATEX_DIR / "sections"
PREAMBLE_TEX = REPORT_ROOT / "pandoc_preamble.tex"
MAIN_TEX = LATEX_DIR / "main.tex"
INCLUDEONLY_TEX = LATEX_DIR / "_includeonly.tex"
OUT_PDF = REPORT_ROOT / "Informe_Final_Policia_Aerea_del_Suelo.pdf"
PARTIAL_PDF = REPORT_ROOT / "Informe_Final_PARTIAL.pdf"

PANDOC_EXE = Path(r"C:\pandoc-3.7.0.2\pandoc.exe")
XELATEX_EXE = Path(r"C:\Users\tglla\AppData\Local\Programs\MiKTeX\miktex\bin\x64\xelatex.exe")

MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
REFCAT14_RE = re.compile(r"\b(?:38\d{3}[A-Z]\d{8}|\d{7}[A-Z]{2}\d{4}[A-Z]|\d{9}[A-Z]{2}\d{2}[A-Z])\b")
TEX_TT_REFCAT_RE = re.compile(r"\\texttt\{((?:38\d{3}[A-Z]\d{8}|\d{7}[A-Z]{2}\d{4}[A-Z]|\d{9}[A-Z]{2}\d{2}[A-Z]))\}")
WEB_URL = "https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura"


def linkify_refcats_in_tex(tex_src: str) -> str:
    """Convert \\texttt{<14-char REFCAT>} into clickable Catastro \\rc{<REFCAT>} macro safely."""
    lines_out = []
    for line in tex_src.splitlines():
        # Never rewrite inside href/hyperlink/hypertarget/includegraphics/url lines where nested links break hyperref
        if any(tok in line for tok in ("\\href{", "\\hyperlink{", "\\hypertarget{", "\\includegraphics", "\\url{", "\\rc{", "\\rcwhite{")):
            lines_out.append(line)
        else:
            lines_out.append(TEX_TT_REFCAT_RE.sub(r"\\rc{\1}", line))
    return "\n".join(lines_out) + ("\n" if tex_src.endswith("\n") else "")


def build_latex_ch3_rp_pair() -> str:
    img_rp = _tex_img(PROJECT_ROOT / "img/El_Fraile_reparcelacion.png")
    img_fc = _tex_img(PROJECT_ROOT / "coastal_corridor/img/FotoFachada_38006A00400359.jpg")
    return rf"""```{{=latex}}
\begin{{center}}
\begin{{minipage}}{{\linewidth}}\centering
\begin{{minipage}}[b]{{0.44\linewidth}}\centering
\includegraphics[width=\linewidth,height=9.2cm,keepaspectratio]{{{img_rp}}}
\end{{minipage}}\hfill
\begin{{minipage}}[b]{{0.53\linewidth}}\centering
\includegraphics[width=\linewidth,height=9.2cm,keepaspectratio]{{{img_fc}}}
\end{{minipage}}\\[4pt]
{{\footnotesize\itshape\color{{slatemuted}} Figura 3.2: Izquierda — capa Registro de la Propiedad (GRAFCAN FincasReg) en El Fraile (\texttt{{SRPA-1}}): fincas individuales en C/ Trujillo frente a manzanas completas bajo una sola finca matriz al oeste (\texttt{{01010673}} en \rc{{38006A00400359}}/\rc{{38006A00400356}}, \texttt{{01018169}} en \rc{{38006A00400384}} y rojo provisional \texttt{{01017827}} en \rc{{38006A00400358}}), con 0 GML pos-Ley 13/2015. Derecha — fotografía catastral de fachada de \rc{{38006A00400359}} (esquina C/ Lacón y C/ Alpende): muros opacos de $\sim$4~m, acometida eléctrica y vivienda consolidada sobre suelo agrario.}}
\end{{minipage}}
\end{{center}}
```"""

# Ordered manifest of persistent LaTeX sections included via \include{sections/<key>}
SECTIONS: list[tuple[str, str, Path | None]] = [
    ("00_cover",            "native_cover",     None),
    ("00_hallazgos",        "native_highlights",None),
    ("01_introduccion",     "markdown",         REPORT_ROOT / "chapters/01_introduccion_presion_territorial.md"),
    ("02_metodologia",      "markdown",         REPORT_ROOT / "chapters/02_metodologia_doble_flujo.md"),
    ("03_piloto_el_fraile", "markdown",         REPORT_ROOT / "chapters/02b_piloto_el_fraile.md"),
    ("04_resultados",       "markdown",         REPORT_ROOT / "chapters/03_resultados_corredor_costero.md"),
    ("05_conclusiones",     "markdown",         REPORT_ROOT / "chapters/04_conclusiones_y_recomendaciones.md"),
    ("05b_personales",      "markdown",         REPORT_ROOT / "chapters/05_conclusiones_personales.md"),
    ("A1_alojamientos",     "markdown",         REPORT_ROOT / "annexes/A1_clasificacion_alojamientos_y_estadisticas.md"),
    ("A2_indice_riesgo",    "markdown",         REPORT_ROOT / "annexes/A2_logica_indice_riesgo.md"),
    ("A3_glosario",         "markdown",         REPORT_ROOT / "annexes/A3_glosario.md"),
    ("A4_bibliografia",     "markdown",         REPORT_ROOT / "annexes/A4_bibliografia_y_tecnologias.md"),
]


def _tex_img(path: Path) -> str:
    return path.resolve().as_posix()


def _idecan_url(lat: float, lon: float) -> str:
    return (
        f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326"
        f"&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    )


def _size_opt(p: Path) -> str:
    name = p.name
    if "south_tenerife_viirs_2015_2025_map" in name:
        return "height=15.4cm,keepaspectratio"
    if "El_Fraile_reparcelacion" in name:
        return "height=10.0cm,keepaspectratio"
    if "fig_viirs_trend_es" in name:
        return "width=0.92\\linewidth"
    if "fig_corridor_overview_map" in name:
        return "width=0.95\\linewidth"
    if "fig_workflow_dual" in name:
        return "width=0.88\\linewidth"
    if "PoC_Arona_ElFraile" in name:
        return "width=0.84\\linewidth"
    if "fig_elfraile_vlm_card_" in name or "det_0093" in name:
        return "width=0.66\\linewidth"
    if "fig_novv_srxx_chart" in name:
        return "width=0.84\\linewidth"
    if "fig_risk_breakdown" in name:
        return "width=0.86\\linewidth"
    if "fig_legal_timeline" in name:
        return "width=0.92\\linewidth"
    return "width=0.95\\linewidth"


def _resolve_img(raw_src: str, source_dir: Path) -> Path:
    p = Path(raw_src)
    if not p.is_absolute():
        p = (source_dir / p).resolve()
    if p.suffix.lower() == ".svg":
        pdf_sib = p.with_suffix(".pdf")
        if pdf_sib.exists():
            p = pdf_sib
    return p


def preprocess_chapter_md(md_text: str, source_dir: Path, sec_key: str) -> str:
    """Prepare one Markdown chapter for Pandoc -> LaTeX fragment export."""
    fig_cap_re = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*\n\*([^\n]+)\*\s*$", re.MULTILINE)

    def repl_fig_cap(m: re.Match) -> str:
        raw_src = m.group(2).strip()
        caption = m.group(3).strip()
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = _resolve_img(raw_src, source_dir)
        opt = _size_opt(p)
        cap_clean = caption.replace("_", "\\_").replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")
        cap_clean = re.sub(r"`([^`]+)`", r"\\texttt{\1}", cap_clean)
        cap_clean = cap_clean.replace("→", "$\\rightarrow$").replace("≥", "$\\ge$").replace("≤", "$\\le$")
        return (
            "```{=latex}\n"
            "\\begin{center}\n"
            "\\begin{minipage}{\\linewidth}\\centering\n"
            f"\\includegraphics[{opt}]{{{p.as_posix()}}}\\\\[3pt]\n"
            f"{{\\footnotesize\\itshape\\color{{slatemuted}} {cap_clean}}}\n"
            "\\end{minipage}\n"
            "\\end{center}\n"
            "```"
        )

    text = fig_cap_re.sub(repl_fig_cap, md_text)

    def repl_md(m: re.Match) -> str:
        raw_src = m.group(2).strip()
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = _resolve_img(raw_src, source_dir)
        opt = _size_opt(p)
        return (
            "```{=latex}\n"
            "\\begin{center}\n"
            f"\\includegraphics[{opt}]{{{p.as_posix()}}}\n"
            "\\end{center}\n"
            "```"
        )

    text = MD_IMG_RE.sub(repl_md, text)

    # Internal jump-back links [label](#hl-REFCAT) -> \hyperlink{hl-REFCAT}{\underline{label}}
    def _hl_link(m: re.Match) -> str:
        lbl = re.sub(r"`([^`]+)`", r"\\texttt{\1}", m.group(1))
        return f"`\\hyperlink{{{m.group(2)}}}{{\\underline{{{lbl}}}}}`{{=latex}}"

    text = re.sub(r"\[([^\]]+)\]\(#(hl-[A-Za-z0-9-]+)\)", _hl_link, text)

    # Chapter 3 side-by-side RP map + Catastro 4m-wall facade photo
    if sec_key == "03_piloto_el_fraile":
        text = text.replace('<div class="rp-pair"></div>', build_latex_ch3_rp_pair())

    # Chapter 4 photo pair
    if sec_key == "04_resultados":
        ch4_card_re = re.compile(r'<div class="card-grid">.*?</div>\s*</div>\s*</div>', re.DOTALL)
        text = ch4_card_re.sub(lambda _: build_latex_ch4_cards(), text)

    # Annex IV web callout
    if sec_key == "A4_bibliografia":
        callout_re = re.compile(r'<div class="web-callout">.*?</div>', re.DOTALL)
        callout_tex = (
            "```{=latex}\n"
            "\\begin{webcallout}\n"
            "\\textbf{Portal web de consulta y descarga de expedientes:} Todos los dosieres individuales en PDF, mapas interactivos y resúmenes están disponibles en "
            f"\\url{{{WEB_URL}}}.\n"
            "\\end{webcallout}\n"
            "```"
        )
        text = callout_re.sub(lambda _: callout_tex, text)

    # Strip remaining HTML wrappers
    text = re.sub(r"</?div[^>]*>", "", text)

    # Pagebreak markers
    text = text.replace("<!-- pagebreak -->", "\n```{=latex}\n\\newpage\n```\n")

    # Clean arrows & minus
    text = text.replace("→", "$\\rightarrow$").replace("↔", "$\\leftrightarrow$").replace("−", "-")

    # Per-section LaTeX table/font tuning (strictly scoped inside each section file!)
    if sec_key == "04_resultados":
        text = text.replace(
            "## 4.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP",
            "## 4.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP\n\n```{=latex}\n\\begingroup\\scriptsize\\setlength{\\tabcolsep}{2.5pt}\\renewcommand{\\arraystretch}{1.12}\n```",
        )
        text = text.replace(
            "\\vspace{4pt}\n\\noindent\n\\begin{minipage}[t]{0.488\\linewidth}\n\\begin{casecard}{riskmed}{\\rcwhite{38001A00400123}",
            "\\endgroup\n\\vspace{4pt}\n\\noindent\n\\begin{minipage}[t]{0.488\\linewidth}\n\\begin{casecard}{riskmed}{\\rcwhite{38001A00400123}",
        )
    elif sec_key == "A1_alojamientos":
        text = text.replace(
            "El cruce espacial de los **`662`**",
            "```{=latex}\n\\begingroup\\footnotesize\\setlength{\\tabcolsep}{3.0pt}\n```\n\nEl cruce espacial de los **`662`**",
        )
        text = text.replace(
            "**Lectura clave y cautela en `SRAR` / `SRPA`:**",
            "```{=latex}\n\\endgroup\n```\n\n**Lectura clave y cautela en `SRAR` / `SRPA`:**",
        )
    elif sec_key == "A3_glosario":
        text = text.replace(
            "# Anexo III — Glosario de Siglas y Términos Técnicos",
            "# Anexo III — Glosario de Siglas y Términos Técnicos\n\n```{=latex}\n\\begingroup\\scriptsize\\renewcommand{\\arraystretch}{1.04}\n```",
        )
        text = text.rstrip() + "\n\n```{=latex}\n\\endgroup\n```\n"
    elif sec_key == "A4_bibliografia":
        text = text.replace(
            "# Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico",
            "# Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico\n\n```{=latex}\n\\begingroup\\scriptsize\\setlength{\\parskip}{2.2pt}\\renewcommand{\\arraystretch}{1.04}\n```",
        )
        text = text.rstrip() + "\n\n```{=latex}\n\\endgroup\n```\n"

    return text


def build_latex_cover_tex() -> str:
    return rf"""% Auto-generated from build_final_report.py (edit here or in build_final_report.py)
\thispagestyle{{empty}}
{{\color{{navy}}\rule{{\linewidth}}{{3pt}}}}\par
\vspace{{7pt}}
{{\sffamily\bfseries\footnotesize\color{{tealaccent}} TRABAJO DE FIN DE ASIGNATURA \textperiodcentered\ URBANISMO Y ANÁLISIS TERRITORIAL \textperiodcentered\ TENERIFE}}\par
\vspace{{5pt}}
{{\sffamily\bfseries\fontsize{{25}}{{29}}\selectfont\color{{navy}} Policía Aérea del Suelo}}\par
\vspace{{5pt}}
{{\large\color{{slatemuted}} Auditoría territorial asistida de edificaciones y alojamientos turísticos en Suelo Rústico y Espacios Naturales Protegidos del Corredor Costero Sur y Oeste de Tenerife}}\par
\vspace{{9pt}}
\begin{{tcolorbox}}[enhanced, colback=softbg, colframe=navy, leftrule=3.5pt, rightrule=0pt, toprule=0pt, bottomrule=0pt, arc=1.5pt, left=10pt, right=10pt, top=7pt, bottom=7pt]
\sffamily\small
\textbf{{Ámbito territorial:}} 12 municipios costeros (El Rosario a Santiago del Teide; 263,4~km\textsuperscript{{2}}, 208,3~km\textsuperscript{{2}} de Suelo Rústico) y 18 Espacios Naturales Protegidos (EENNPP).\\[2pt]
\textbf{{Enfoque metodológico:}} Doble flujo complementario — Directo (ortofoto + Catastro + IA) e Inverso (Registro Turístico + mercado online $\rightarrow$ Planeamiento + Catastro + Registro Oficial de CEE).\\[2pt]
\textbf{{Portal web y dosieres:}} \href{{{WEB_URL}}}{{\underline{{structuredguy.github.io/Canary-Islands-Land-Classification}}}} (Trabajo de Fin de Asignatura).\\[2pt]
\textbf{{Autor:}} Tomás González Llarena \textperiodcentered\ Trabajo de Fin de Asignatura (Urbanismo y Análisis Territorial) \textperiodcentered\ 24 de diciembre de 2026.
\end{{tcolorbox}}
\vspace{{7pt}}
\noindent
\begin{{minipage}}[t]{{0.238\linewidth}}
\begin{{tcolorbox}}[enhanced, colback=navy, colframe=navy, arc=2.5pt, left=4pt, right=4pt, top=6pt, bottom=6pt, halign=center]
{{\sffamily\bfseries\Large\color{{white}} 12 / 18}}\\[1pt]
{{\sffamily\scriptsize\color{{softbg}} Municipios y EENNPP}}
\end{{tcolorbox}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.238\linewidth}}
\begin{{tcolorbox}}[enhanced, colback=tealaccent, colframe=tealaccent, arc=2.5pt, left=4pt, right=4pt, top=6pt, bottom=6pt, halign=center]
{{\sffamily\bfseries\Large\color{{white}} 4.678}}\\[1pt]
{{\sffamily\scriptsize\color{{softbg}} Edificios SR* (420 pisc.)}}
\end{{tcolorbox}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.238\linewidth}}
\begin{{tcolorbox}}[enhanced, colback=riskmed, colframe=riskmed, arc=2.5pt, left=4pt, right=4pt, top=6pt, bottom=6pt, halign=center]
{{\sffamily\bfseries\Large\color{{white}} 2.535}}\\[1pt]
{{\sffamily\scriptsize\color{{softbg}} Obras sin catastrar}}
\end{{tcolorbox}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.238\linewidth}}
\begin{{tcolorbox}}[enhanced, colback=riskhigh, colframe=riskhigh, arc=2.5pt, left=4pt, right=4pt, top=6pt, bottom=6pt, halign=center]
{{\sffamily\bfseries\Large\color{{white}} 8 / 8}}\\[1pt]
{{\sffamily\scriptsize\color{{softbg}} Alertas ENP sin CEE}}
\end{{tcolorbox}}
\end{{minipage}}
\vspace{{7pt}}
{{\color{{bordergray}}\rule{{\linewidth}}{{0.8pt}}}}\par
\vspace{{2pt}}
\tableofcontents
"""


def build_latex_highlights_tex() -> str:
    img_cm = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg")
    img_ha = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg")
    img_tp = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38001A01100082_cotejo_fachada.jpg")
    img_gz = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38006A00200016_vista_3d.jpg")
    img_pl = _tex_img(REPORT_ROOT / "figures/fig_elfraile_pool_002200800CS30B.jpg")
    img_rp = _tex_img(REPORT_ROOT / "figures/fig_elfraile_reparcelacion_rp_crop.jpg")
    img_cn = _tex_img(REPORT_ROOT / "figures/fig_elfraile_camping_nauta_38006A00400280.jpg")
    img_if = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_audit/media/barranco_del_infierno/barranco_del_infierno_01_jardines_de_ifonche_place_0.jpg")

    ide_pl = _idecan_url(28.019061, -16.665717)
    ide_rp = _idecan_url(28.019183, -16.667505)
    ide_cn = _idecan_url(28.028475, -16.663012)

    return rf"""% Auto-generated from build_final_report.py (strict REFCAT-only cards)
\section{{Hallazgos Destacados — Galería de Casos Verificados}}

Antes de detallar la metodología, esta galería reúne \textbf{{ocho fincas representativas}} identificadas exclusivamente por su \textbf{{Referencia Catastral (\texttt{{REFCAT}})}}, verificadas sobre fotografía aérea oficial (\texttt{{12,5~cm}}), vista tridimensional, Registro de la Propiedad y pie de calle. En los capítulos posteriores se enlaza directamente de vuelta a cada finca sin repetir imágenes.

\vspace{{4pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38006A00200020}}{{}}
\begin{{casecard}}{{riskhigh}}{{\rcwhite{{38006A00200020}} \textperiodcentered\ Casa Martin — Mta. Guaza}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_cm}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Arona (\texttt{{SRPA-1}}, 1995) \textperiodcentered\ 37,8~m del Monumento Natural}}\\[2pt]
Conjunto de 675~m\textsuperscript{{2}} anunciado en Booking.com con \textbf{{0 registros VV}} y \textbf{{0 CEE oficiales}}. Vista de mayo 2026 muestra bloque visto sin revestir, pintura desconchada y escombros.\\[2pt]
\href{{{WEB_URL}/casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf}}{{\underline{{Descargar dosier PDF de 38006A00200020}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38001A00400128}}{{}}
\begin{{casecard}}{{riskhigh}}{{\rcwhite{{38001A00400128}} \textperiodcentered\ Hacienda Lomo Cardón — Infierno}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_ha}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Adeje (\texttt{{SRPN}}, 1988) \textperiodcentered\ Interior Reserva Natural Especial}}\\[2pt]
Declarada como uso agrario pero oculta \textbf{{636~m\textsuperscript{{2}} de vivienda}} (incluyendo semisótano de 184~m\textsuperscript{{2}}) + piscina de \textbf{{126~m\textsuperscript{{2}}}}. Anuncio activo en Vrbo a 55~m, \textbf{{0 VV}} y \textbf{{0 CEE}}.\\[2pt]
\href{{{WEB_URL}/casos/01_38001A00400128_Barranco_del_Infierno.pdf}}{{\underline{{Descargar dosier PDF de 38001A00400128}}}}
\end{{casecard}}
\end{{minipage}}

\vspace{{6pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38001A01100082}}{{}}
\begin{{casecard}}{{riskmed}}{{\rcwhite{{38001A01100082}} \textperiodcentered\ Tenplata — Bco. de Erques}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_tp}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Adeje (\texttt{{SRPN}}, 2002) \textperiodcentered\ Interior Paisaje Protegido}}\\[2pt]
Cotejo fotográfico demuestra que la casa alquilada es de \textbf{{2002 (pos-Ley 12/1994)}} en suelo agrario (108~m\textsuperscript{{2}} vivienda + porche metálico sin catastrar) con \textbf{{0 CEE}}; la inscripción VV y el CEE \texttt{{G}} figuran en la parcela vecina \rc{{38001A01100096}} (1989).\\[2pt]
\href{{{WEB_URL}/casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf}}{{\underline{{Descargar dosier PDF de 38001A01100082}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38006A00200016}}{{}}
\begin{{casecard}}{{tealaccent}}{{\rcwhite{{38006A00200016}} \textperiodcentered\ Ampliación — Montaña de Guaza}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_gz}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Arona (\texttt{{SRPN-1}}, 1990) \textperiodcentered\ Interior Monumento Natural}}\\[2pt]
Vivienda original de 117~m\textsuperscript{{2}} a la que se adosa una gran \textbf{{ala de cubierta de teja de 358~m\textsuperscript{{2}} sin cartografiar}} en Catastro dentro del Monumento Natural (\textbf{{0 CEE oficiales}}).\\[2pt]
\href{{{WEB_URL}/casos/04_38006A00200016_Montana_de_Guaza.pdf}}{{\underline{{Descargar dosier PDF de 38006A00200016}}}}
\end{{casecard}}
\end{{minipage}}

\newpage
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-002200800CS30B}}{{}}
\begin{{casecard}}{{navy}}{{\rcwhite{{002200800CS30B}} \textperiodcentered\ Piscina «alberca» y VV — El Fraile}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_pl}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Arona (\texttt{{SRPA-1}}, 1997) \textperiodcentered\ Estrella del Sur (C/ Trujillo 2)}}\\[2pt]
Piscina orgánica (20,3~m\textsuperscript{{2}}, 0 plantas sobre rasante) fusionada en Catastro con vivienda de 184~m\textsuperscript{{2}}. Cuenta con inscripción oficial \textbf{{VV-38-4-0090803}} (\emph{{Angel}}, 6 plazas) y \textbf{{1 CEE}} pese a ubicarse en suelo agrario.\\[2pt]
\href{{{WEB_URL}/map.html?refcat=002200800CS30B}}{{\underline{{Abrir en Leaflet}}}} \textperiodcentered\ \href{{{ide_pl}}}{{\underline{{Ver en IDECanarias}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38006A00400359}}{{}}
\begin{{casecard}}{{riskmed}}{{\rcwhite{{38006A00400359}} \textperiodcentered\ Parcelaciones y RP — Estrella del Sur}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_rp}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Arona (\texttt{{SRPA-1}}) \textperiodcentered\ También \rc{{38006A00400384}}, \rc{{38006A00400358}}, \rc{{38006A00400356}}}}\\[2pt]
Capa \emph{{Registro de la Propiedad}} (GRAFCAN): frente a las fincas individuales al este (C/ Trujillo), cada manzana urbanizada sobre \texttt{{SRPA-1}} consta bajo \textbf{{una sola finca matriz}} (puntos amarillos \texttt{{01010673}}, \texttt{{01018169}} y rojo provisional \texttt{{01017827}}) y \textbf{{0 GML pos-Ley 13/2015}}.\\[2pt]
\href{{{WEB_URL}/map.html?refcat=38006A00400359}}{{\underline{{Abrir en Leaflet}}}} \textperiodcentered\ \href{{{ide_rp}}}{{\underline{{Ver en IDECanarias}}}}
\end{{casecard}}
\end{{minipage}}

\vspace{{6pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-38006A00400280}}{{}}
\begin{{casecard}}{{riskhigh}}{{\rcwhite{{38006A00400280}} \textperiodcentered\ Camping Nauta — El Fraile}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_cn}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Arona (\texttt{{SRPT}}/\texttt{{SRPA-1}}, 1988) \textperiodcentered\ 65.709~m\textsuperscript{{2}} (Cl. Braulio Lorenzo)}}\\[2pt]
Complejo reglado (5.867~m\textsuperscript{{2}} Deportivo/Hostelería + piscina en trébol al SO; \textbf{{0~m\textsuperscript{{2}} Vivienda}}) cuya mitad este (\texttt{{SRPA-1}}) suma \textbf{{32 caravanas/bungalows sin catastrar}} (contorno rojo) y \textbf{{4 anuncios en Google Maps}} con \textbf{{0 VV}} y \textbf{{0 CEE}}.\\[2pt]
\href{{{WEB_URL}/map.html?refcat=38006A00400280}}{{\underline{{Leaflet}}}} \textperiodcentered\ \href{{{ide_cn}}}{{\underline{{IDECanarias}}}} \textperiodcentered\ \href{{https://sunwavetenerife.com/}}{{\underline{{SunWaveTenerife}}}} \textperiodcentered\ \href{{https://stays.dogfriendlyretreats.com/hotel/arona/casa-soleada-433887}}{{\underline{{Casa Soleada}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\hypertarget{{hl-002400200CS31C}}{{}}
\begin{{casecard}}{{tealaccent}}{{\rcwhite{{002400200CS31C}} \textperiodcentered\ Jardines de Ifonche — Infierno}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_if}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Adeje (\texttt{{SRPN}}, 1900, 174~m\textsuperscript{{2}}) \textperiodcentered\ 8,7~m de la Reserva Natural}}\\[2pt]
Alojamiento boutique con habitaciones cueva excavadas en roca volcánica junto al límite del Barranco del Infierno; consta con \textbf{{0 registros en VV}}, \textbf{{0 en Casas Rurales}} y \textbf{{0 CEE oficiales}}.\\[2pt]
\href{{{WEB_URL}/casos/Informe_Corredor_18_EENNPP.pdf}}{{\underline{{Ver resumen del corredor 18 EENNPP (PDF)}}}}
\end{{casecard}}
\end{{minipage}}
"""


def build_latex_ch4_cards() -> str:
    img_vd = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400123_streetview.jpg")
    img_er = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A01100074_vista_3d.jpg")
    return rf"""```{{=latex}}
\vspace{{4pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{riskmed}}{{\rcwhite{{38001A00400123}} \textperiodcentered\ Villa Diana — Bco. del Infierno}}
\includegraphics[width=\linewidth,height=3.8cm,keepaspectratio=false]{{{img_vd}}}\\[3pt]
\sffamily\footnotesize
Muro opaco y barrera de acceso (Street View mayo 2026) ocultando vivienda de 344~m\textsuperscript{{2}} y piscina de 46,5~m\textsuperscript{{2}} bajo etiqueta agraria (0 CEE). \href{{{WEB_URL}/casos/02_38001A00400123_Barranco_del_Infierno.pdf}}{{\underline{{Ver PDF}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{tealaccent}}{{\rcwhite{{38001A01100074}} \textperiodcentered\ Finca con piscina — Bco. de Erques}}
\includegraphics[width=\linewidth,height=3.8cm,keepaspectratio=false]{{{img_er}}}\\[3pt]
\sffamily\footnotesize
Tres volúmenes residenciales y piscina (1993) enclavados entre invernaderos de platanera dentro del Paisaje Protegido (0 CEE oficiales). \href{{{WEB_URL}/casos/03_38001A01100074_Barranco_de_Erques.pdf}}{{\underline{{Ver PDF}}}}
\end{{casecard}}
\end{{minipage}}
```
"""


def build_latex_personal_tex() -> str:
    return r"""% Author personal conclusions placeholder page (pink-and-olive)
\thispagestyle{empty}
\pagecolor{personalpink}
\color{personalolive}
\addcontentsline{toc}{section}{Conclusiones Personales}
\begin{tcolorbox}[enhanced, colback=personalolive, colframe=personalolive, arc=2pt, boxrule=0pt, left=7pt, right=7pt, top=3pt, bottom=3pt, width=7.2cm]
\sffamily\bfseries\footnotesize\color{personalpink} ESPACIO RESERVADO \textperiodcentered\ REDACCIÓN DEL AUTOR
\end{tcolorbox}
\vspace{4pt}
{\sffamily\bfseries\fontsize{20}{24}\selectfont\color{personalolivedark} Conclusiones Personales}\par
\vspace{3pt}
{\color{personalolive}\rule{\linewidth}{1.6pt}}\par
\vspace{8pt}
{\normalsize\color{personalolive}
\textbf{Recordatorio para el autor:} sustituye este bloque antes de la entrega definitiva por tu valoración personal sobre el alcance del trabajo, las dificultades prácticas encontradas (planeamiento anulado de Arona, desfase catastral, geocodificación turística y control visual) y tu reflexión sobre la gestión del suelo rústico protegido en Tenerife.
}\par
\vspace{10pt}
\begin{tcolorbox}[enhanced, colback=white!65!personalpink, colframe=personalolive, leftrule=4pt, rightrule=0.8pt, toprule=0.8pt, bottomrule=0.8pt, arc=3pt, left=12pt, right=12pt, top=9pt, bottom=9pt]
{\sffamily\bfseries\color{personalolivedark} Puntos sugeridos para completar}\par\vspace{5pt}
\color{personalolive}\small
\begin{itemize}
  \item \textbf{Valoración del fenómeno territorial:} qué te llamó más la atención al cruzar la evolución luminosa nocturna NOAA VIIRS (2015--2025) con los casos reales en Barranco del Infierno, Barranco de Erques y Montaña de Guaza.
  \item \textbf{Lección metodológica personal:} por qué el enfoque de doble flujo y la verificación humana a pie de calle marcaron la diferencia frente a la detección automática aislada.
  \item \textbf{Reflexión institucional y ética:} equilibrio entre el derecho de propiedad, la economía rural/turística y la conservación efectiva de los Espacios Naturales Protegidos de Canarias.
  \item \textbf{Líneas futuras personales:} cómo escalarías esta herramienta al resto de la isla o al conjunto del archipiélago canario.
\end{itemize}
\end{tcolorbox}
\vspace{12pt}
\begin{tcolorbox}[enhanced, colback=white!40!personalpink, colframe=personalolive, borderline={1pt}{0pt}{personalolive,dashed}, boxrule=0pt, arc=3pt, height=11.5cm, left=12pt, right=12pt, top=10pt]
\itshape\small\color{personalolive}
[ Espacio reservado para tus conclusiones personales — editar en \texttt{final\_report/latex/sections/05b\_personales.tex} (o en \texttt{build\_final\_report.py}) y recompilar con \texttt{build\_final\_report.py --only 05b\_personales} ]
\end{tcolorbox}
\clearpage
\nopagecolor
\color{slatebody}
"""


def convert_md_to_tex(md_path: Path, tex_path: Path, sec_key: str, force: bool = False) -> bool:
    """Convert one Markdown file -> persistent LaTeX fragment via Pandoc (incremental mtime check)."""
    script_mtime = Path(__file__).stat().st_mtime
    if not force and tex_path.exists():
        if tex_path.stat().st_mtime >= max(md_path.stat().st_mtime, script_mtime):
            return False

    raw_md = md_path.read_text(encoding="utf-8")
    prep_md = preprocess_chapter_md(raw_md, md_path.parent, sec_key)

    cmd = [
        str(PANDOC_EXE),
        "--from=markdown+pipe_tables+raw_attribute+fenced_code_blocks+backtick_code_blocks+strikeout+tex_math_dollars",
        "--to=latex",
        "--columns=95",
    ]
    res = subprocess.run(cmd, input=prep_md, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Pandoc fragment failed for {sec_key}: {res.stderr[:1200]}")

    header = f"% Auto-generated from {md_path.relative_to(REPORT_ROOT).as_posix()} via Pandoc\n"
    tex_body = linkify_refcats_in_tex(res.stdout)
    tex_path.write_text(header + tex_body, encoding="utf-8")
    return True


def write_master_tex() -> None:
    """Write clean, human-auditable `final_report/latex/main.tex` using standard \\include{}."""
    includes = "\n".join(f"\\include{{sections/{key}}}" for key, _, _ in SECTIONS)
    main_src = (
        "% Master XeLaTeX document — editable and auditable directly in TeXstudio / VS Code\n"
        "% Partial builds toggle \\includeonly{...} in _includeonly.tex (or via build_final_report.py --only ...)\n"
        "\\documentclass[10pt,a4paper]{article}\n"
        "\\input{../pandoc_preamble.tex}\n"
        "\\IfFileExists{_includeonly.tex}{\\input{_includeonly.tex}}{}\n"
        "\n"
        "\\begin{document}\n"
        f"{includes}\n"
        "\\end{document}\n"
    )
    MAIN_TEX.write_text(main_src, encoding="utf-8")


def run_xelatex(passes: int = 2) -> None:
    cmd = [
        str(XELATEX_EXE),
        "-interaction=nonstopmode",
        "-halt-on-error",
        "main.tex",
    ]
    for p in range(1, passes + 1):
        res = subprocess.run(cmd, cwd=str(LATEX_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=False)
        if res.returncode != 0:
            # Show the tail of main.log for crisp diagnostics
            log_p = LATEX_DIR / "main.log"
            tail = log_p.read_text(encoding="utf-8", errors="replace")[-2500:] if log_p.exists() else res.stdout[-2500:]
            print(tail)
            raise RuntimeError(f"XeLaTeX pass {p} failed (rc={res.returncode})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Modular Markdown -> LaTeX -> XeLaTeX compiler with \\includeonly support.")
    parser.add_argument("--only", default="", help="Comma-separated section keys for fast partial \\includeonly build.")
    parser.add_argument("--force", action="store_true", help="Force re-converting all Markdown chapters to .tex.")
    parser.add_argument("--tex-only", action="store_true", help="Regenerate persistent .tex files without running XeLaTeX.")
    parser.add_argument("--list", action="store_true", help="List available section keys and exit.")
    args = parser.parse_args(argv)

    valid_keys = [k for k, _, _ in SECTIONS]
    if args.list:
        print("Available section keys for --only:")
        for k, kind, src in SECTIONS:
            src_s = src.relative_to(REPORT_ROOT).as_posix() if src else f"({kind})"
            print(f"  {k:22s} <- {src_s}")
        return 0

    if not PANDOC_EXE.exists():
        raise FileNotFoundError(f"Pandoc not found: {PANDOC_EXE}")
    if not XELATEX_EXE.exists():
        raise FileNotFoundError(f"XeLaTeX not found: {XELATEX_EXE}")

    LATEX_DIR.mkdir(parents=True, exist_ok=True)
    SECTIONS_DIR.mkdir(parents=True, exist_ok=True)

    # Determine selected sections for --only
    selected: list[str] = []
    if args.only.strip():
        selected = [s.strip() for s in args.only.split(",") if s.strip()]
        bad = [s for s in selected if s not in valid_keys]
        if bad:
            raise ValueError(f"Unknown section key(s): {bad}. Valid keys: {valid_keys}")

    # Generate/update persistent sections/*.tex
    updated = []
    for key, kind, src_md in SECTIONS:
        tex_path = SECTIONS_DIR / f"{key}.tex"
        if selected and key not in selected and tex_path.exists() and not args.force:
            continue
        if kind == "native_cover":
            tex_path.write_text(build_latex_cover_tex(), encoding="utf-8")
            updated.append(key)
        elif kind == "native_highlights":
            tex_path.write_text(build_latex_highlights_tex(), encoding="utf-8")
            updated.append(key)
        elif kind == "native_personal":
            tex_path.write_text(build_latex_personal_tex(), encoding="utf-8")
            updated.append(key)
        elif kind == "markdown" and src_md is not None:
            if convert_md_to_tex(src_md, tex_path, key, force=args.force):
                updated.append(key)

    write_master_tex()
    print(f"Persistent LaTeX ready in {LATEX_DIR} (updated {len(updated)} section(s): {', '.join(updated) or 'none'})")

    if args.tex_only:
        return 0

    if selected:
        inc_line = "\\includeonly{" + ",".join(f"sections/{k}" for k in selected) + "}\n"
        INCLUDEONLY_TEX.write_text(inc_line, encoding="utf-8")
        print(f"Partial build via {inc_line.strip()}")
        run_xelatex(passes=1)
        shutil.copy2(LATEX_DIR / "main.pdf", PARTIAL_PDF)
        print(f"OK Partial PDF: {PARTIAL_PDF} ({PARTIAL_PDF.stat().st_size:,} bytes)")
    else:
        INCLUDEONLY_TEX.write_text("% Full build (no \\includeonly restriction)\n", encoding="utf-8")
        run_xelatex(passes=2)
        shutil.copy2(LATEX_DIR / "main.pdf", OUT_PDF)
        print(f"OK Full PDF: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
