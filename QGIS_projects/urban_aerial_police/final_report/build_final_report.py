"""Modular Markdown -> Pandoc + XeLaTeX PDF compiler (authentic LaTeX typography & kerning).

Expands LaTeX-style `{{include: path/to/file.md}}` directives from `Informe_Final.md`,
maps vector `.svg` figures to their companion vector `.pdf` files for XeLaTeX,
converts custom cover / highlight cards / pink-and-olive personal page blocks to
native LaTeX (`tcolorbox` + `\\pagecolor`), and compiles a standalone A4 PDF via:
  pandoc --from=markdown --pdf-engine=xelatex (Latin Modern Roman + microtype + Spanish babel).

Zero Chromium Skia kerning defects. Zero manual LaTeX translation needed to edit chapters.

Usage:
  C:\\Python312\\python.exe final_report\\build_final_report.py
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys


REPORT_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = REPORT_ROOT.parent
MASTER_MD = REPORT_ROOT / "Informe_Final.md"
PREAMBLE_TEX = REPORT_ROOT / "pandoc_preamble.tex"
OUT_PDF = REPORT_ROOT / "Informe_Final_Policia_Aerea_del_Suelo.pdf"
SCRATCH_DIR = Path(
    r"C:\Users\tglla\.gemini\antigravity\brain\741fcb3b-4ee5-4184-b92a-4071d79e0136\scratch"
)
PANDOC_EXE = Path(r"C:\pandoc-3.7.0.2\pandoc.exe")
XELATEX_EXE = Path(r"C:\Users\tglla\AppData\Local\Programs\MiKTeX\miktex\bin\x64\xelatex.exe")

INCLUDE_RE = re.compile(r"^\s*\{\{\s*include:\s*([^}\s]+)\s*\}\}\s*$", re.MULTILINE)
MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

WEB_URL = "https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura"


def _tex_img(path: Path) -> str:
    return path.resolve().as_posix()


def rebase_and_vectorize_images(md_text: str, source_dir: Path) -> str:
    """Resolve relative image paths, swap `.svg` -> vector `.pdf`, and center all figures in LaTeX."""
    fig_cap_re = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*\n\*([^\n]+)\*\s*$", re.MULTILINE)

    def _resolve_img(raw_src: str) -> Path:
        p = Path(raw_src)
        if not p.is_absolute():
            p = (source_dir / p).resolve()
        if p.suffix.lower() == ".svg":
            pdf_sib = p.with_suffix(".pdf")
            if pdf_sib.exists():
                p = pdf_sib
        return p

    def _size_opt(p: Path) -> str:
        if "tenerife_urban_expansion_2017_2025" in p.name:
            return "height=14.2cm,keepaspectratio"
        if "fig_novv_srxx_chart" in p.name:
            return "width=0.84\\linewidth"
        if "fig_risk_breakdown" in p.name:
            return "width=0.86\\linewidth"
        if "PoC_Arona_ElFraile" in p.name:
            return "width=0.92\\linewidth"
        return "width=0.95\\linewidth"

    def repl_fig_cap(m: re.Match) -> str:
        raw_src = m.group(2).strip()
        caption = m.group(3).strip()
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = _resolve_img(raw_src)
        opt = _size_opt(p)
        # Escape LaTeX special chars lightly inside caption while keeping italic style
        cap_clean = caption.replace("_", "\\_").replace("%", "\\%").replace("&", "\\&")
        cap_clean = re.sub(r"`([^`]+)`", r"\\texttt{\1}", cap_clean)
        cap_clean = cap_clean.replace("→", "$\\rightarrow$")
        return (
            "```{=latex}\n"
            "\\begin{center}\n"
            f"\\includegraphics[{opt}]{{{p.as_posix()}}}\\\\[3pt]\n"
            f"{{\\footnotesize\\itshape\\color{{slatemuted}} {cap_clean}}}\n"
            "\\end{center}\n"
            "```"
        )

    out = fig_cap_re.sub(repl_fig_cap, md_text)

    def repl_md(m: re.Match) -> str:
        raw_src = m.group(2).strip()
        if raw_src.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = _resolve_img(raw_src)
        opt = _size_opt(p)
        return (
            "```{=latex}\n"
            "\\begin{center}\n"
            f"\\includegraphics[{opt}]{{{p.as_posix()}}}\n"
            "\\end{center}\n"
            "```"
        )

    return MD_IMG_RE.sub(repl_md, out)


def expand_includes(md_path: Path, seen: set[Path] | None = None) -> str:
    resolved = md_path.resolve()
    seen = set(seen or set())
    if resolved in seen:
        raise RuntimeError(f"Circular include detected: {resolved}")
    seen.add(resolved)

    text = resolved.read_text(encoding="utf-8")
    text = rebase_and_vectorize_images(text, resolved.parent)

    def repl(match: re.Match) -> str:
        rel = match.group(1).strip()
        target = (resolved.parent / rel).resolve()
        if not target.exists():
            raise FileNotFoundError(f"Included Markdown file not found: {target}")
        return expand_includes(target, seen)

    return INCLUDE_RE.sub(repl, text)


def build_latex_cover_block() -> str:
    img1 = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg")
    img2 = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg")
    img3 = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38001A01100082_anuncio_ext.jpg")
    return rf"""```{{=latex}}
\thispagestyle{{empty}}
{{\color{{navy}}\rule{{\linewidth}}{{3pt}}}}\par
\vspace{{6pt}}
{{\sffamily\bfseries\footnotesize\color{{tealaccent}} TRABAJO DE FIN DE ASIGNATURA \textperiodcentered\ URBANISMO Y ANÁLISIS TERRITORIAL \textperiodcentered\ TENERIFE}}\par
\vspace{{5pt}}
{{\sffamily\bfseries\fontsize{{24}}{{28}}\selectfont\color{{navy}} Policía Aérea del Suelo}}\par
\vspace{{4pt}}
{{\large\color{{slatemuted}} Auditoría territorial asistida de edificaciones y alojamientos turísticos en Suelo Rústico y Espacios Naturales Protegidos del Corredor Costero Sur y Oeste de Tenerife}}\par
\vspace{{8pt}}
\begin{{tcolorbox}}[enhanced, colback=softbg, colframe=navy, leftrule=3.5pt, rightrule=0pt, toprule=0pt, bottomrule=0pt, arc=1.5pt, left=10pt, right=10pt, top=7pt, bottom=7pt]
\sffamily\small
\textbf{{Ámbito territorial:}} 12 municipios costeros (El Rosario a Santiago del Teide; 263,4~km\textsuperscript{{2}}, 208,3~km\textsuperscript{{2}} de Suelo Rústico) y 18 Espacios Naturales Protegidos (EENNPP).\\[2pt]
\textbf{{Enfoque metodológico:}} Doble flujo complementario — Directo (ortofoto + Catastro + IA) e Inverso (Registro Turístico + mercado online $\rightarrow$ Planeamiento + Catastro + Registro Oficial de CEE).\\[2pt]
\textbf{{Portal web y expedientes completos:}} \href{{{WEB_URL}}}{{\underline{{structuredguy.github.io/.../Trabajo\_Fin\_Asignatura}}}}\\[2pt]
\textbf{{Fecha de edición:}} 23 de diciembre de 2026.
\end{{tcolorbox}}
\vspace{{6pt}}
\noindent
\begin{{minipage}}[t]{{0.32\linewidth}}\centering
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img1}}}\\[-1pt]
{{\sffamily\scriptsize\color{{slatemuted}} Casa Martin (Guaza, 1995)}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.32\linewidth}}\centering
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img2}}}\\[-1pt]
{{\sffamily\scriptsize\color{{slatemuted}} Hacienda Lomo Cardón (Infierno)}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.32\linewidth}}\centering
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img3}}}\\[-1pt]
{{\sffamily\scriptsize\color{{slatemuted}} Tenplata (Erques, 2002)}}
\end{{minipage}}
\vspace{{6pt}}
{{\color{{bordergray}}\rule{{\linewidth}}{{0.8pt}}}}\par
\vspace{{2pt}}
\tableofcontents
```
"""


def build_latex_highlights_block() -> str:
    img_cm = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg")
    img_ha = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg")
    img_tp = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38001A01100082_cotejo_fachada.jpg")
    img_gz = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38006A00200016_vista_3d.jpg")
    return rf"""# Hallazgos Destacados — Casos de Máximo Riesgo Verificados

Antes de entrar en el detalle metodológico, esta galería presenta **cuatro propiedades emblemáticas** (una por ficha) descubiertas en el corredor costero Sur y Oeste de Tenerife. Todas han sido verificadas visualmente (ortofoto `12,5 cm`, vista 3D y pie de calle) y cotejadas contra el Registro Oficial de CEE de Canarias (**0 certificados inscritos** en las cuatro fincas).

```{{=latex}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{riskhigh}}{{1 \textperiodcentered\ Casa Martin — Montaña de Guaza (Riesgo 90)}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_cm}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Flujo Inverso \textperiodcentered\ Ref. \texttt{{38006A00200020}} (Arona, \texttt{{SRPA-1}}, 1995)}}\\[2pt]
Conjunto de 675~m\textsuperscript{{2}} a 37,8~m del Monumento Natural. Anunciado en Booking.com con \textbf{{0 registros VV}} y \textbf{{0 CEE oficiales}}. Vista de mayo 2026 muestra bloque visto sin revestir, pintura desconchada y escombros.\\[2pt]
\href{{{WEB_URL}/casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf}}{{\underline{{Descargar dosier PDF de Casa Martin}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{riskhigh}}{{2 \textperiodcentered\ Hacienda Lomo Cardón — Bco. del Infierno (Riesgo 90)}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_ha}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Convergencia AMBOS Flujos \textperiodcentered\ Ref. \texttt{{38001A00400128}} (Adeje, \texttt{{SRPN}}, 1988)}}\\[2pt]
Declarada como \texttt{{2\_agriculture}} pero oculta \textbf{{636~m\textsuperscript{{2}} de vivienda}} (incluyendo semisótano de 184~m\textsuperscript{{2}}) + piscina de \textbf{{126~m\textsuperscript{{2}}}}. Anuncio activo en Vrbo a 55~m, \textbf{{0 VV}} y \textbf{{0 CEE}}.\\[2pt]
\href{{{WEB_URL}/casos/01_38001A00400128_Barranco_del_Infierno.pdf}}{{\underline{{Descargar dosier PDF de Hacienda Lomo Cardón}}}}
\end{{casecard}}
\end{{minipage}}

\vspace{{6pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{riskmed}}{{3 \textperiodcentered\ Tenplata / Templata — Bco. de Erques (Riesgo 80)}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_tp}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Flujo Inverso \textperiodcentered\ Ref. verificada \texttt{{38001A01100082}} (Adeje, \texttt{{SRPN}}, 2002)}}\\[2pt]
Cotejo fotográfico demuestra que la casa alquilada es de \textbf{{2002 (pos-Ley 12/1994)}} en suelo agrario (108~m\textsuperscript{{2}} vivienda + porche metálico sin catastrar) con \textbf{{0 CEE}}; la inscripción VV y el CEE \texttt{{G}} figuran en la parcela vecina (\texttt{{00096}}, 1989).\\[2pt]
\href{{{WEB_URL}/casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf}}{{\underline{{Descargar dosier PDF de Tenplata}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{tealaccent}}{{4 \textperiodcentered\ Ampliación sin catastrar — Montaña de Guaza (Riesgo 80)}}
\includegraphics[width=\linewidth,height=4.7cm,keepaspectratio=false]{{{img_gz}}}\\[4pt]
\sffamily\footnotesize
\textbf{{Flujo Directo (IA Fase 2/3) \textperiodcentered\ Ref. \texttt{{38006A00200016}} (Arona, \texttt{{SRPN-1}}, 1990)}}\\[2pt]
Vivienda original de 117~m\textsuperscript{{2}} a la que se adosa una gran \textbf{{ala de cubierta de teja de 358~m\textsuperscript{{2}} sin cartografiar}} en Catastro dentro del Monumento Natural (\textbf{{0 CEE oficiales}}).\\[2pt]
\href{{{WEB_URL}/casos/04_38006A00200016_Montana_de_Guaza.pdf}}{{\underline{{Descargar dosier PDF de Montaña de Guaza}}}}
\end{{casecard}}
\end{{minipage}}
```
"""


def build_latex_elfraile_trio() -> str:
    img_pool = _tex_img(REPORT_ROOT / "figures/fig_elfraile_pool_002200800CS30B.jpg")
    img_car = _tex_img(PROJECT_ROOT / "vlm_cards_ctx/det_0026.jpg")
    img_g93 = _tex_img(PROJECT_ROOT / "vlm_cards_ctx/det_0093.jpg")
    return rf"""```{{=latex}}
\vspace{{4pt}}
\noindent
\begin{{minipage}}[t]{{0.322\linewidth}}
\begin{{casecard}}{{navy}}{{Piscina «alberca» (\texttt{{002200800CS30B}})}}
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img_pool}}}\\[2pt]
\sffamily\scriptsize
Piscina orgánica/riñón de 20,3~m\textsuperscript{{2}} (\texttt{{floors = 0}}) fusionada en Catastro con vivienda de 184~m\textsuperscript{{2}} en Estrella del Sur.
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.322\linewidth}}
\begin{{casecard}}{{riskmed}}{{Parque caravanas/bungalows (ID 26)}}
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img_car}}}\\[2pt]
\sffamily\scriptsize
Finca \texttt{{38006A00400280}} (16.464~m\textsuperscript{{2}}): 32 viviendas/bungalows sin catastrar (4.150~m\textsuperscript{{2}}) recuperados con splitting.
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.322\linewidth}}
\begin{{casecard}}{{tealaccent}}{{Cubierta verde + piscina (ID 93)}}
\includegraphics[width=\linewidth,height=3.4cm,keepaspectratio=false]{{{img_g93}}}\\[2pt]
\sffamily\scriptsize
Cubierta plana verde (254~m\textsuperscript{{2}}) + piscina redonda de 3~m (5,6~m\textsuperscript{{2}}): pista contextual clave de Gemini v3.
\end{{casecard}}
\end{{minipage}}
```
"""


def build_latex_ch3_cards() -> str:
    img_vd = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400123_streetview.jpg")
    img_if = _tex_img(PROJECT_ROOT / "coastal_corridor/enp_vv_audit/media/barranco_del_infierno/barranco_del_infierno_01_jardines_de_ifonche_place_0.jpg")
    return rf"""```{{=latex}}
\vspace{{4pt}}
\noindent
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{riskmed}}{{Barranco del Infierno — Villa Diana (\texttt{{38001A00400123}})}}
\includegraphics[width=\linewidth,height=3.9cm,keepaspectratio=false]{{{img_vd}}}\\[3pt]
\sffamily\footnotesize
Muro opaco y barrera de acceso (Street View mayo 2026) ocultando vivienda de 344~m\textsuperscript{{2}} y piscina de 46,5~m\textsuperscript{{2}} bajo etiqueta agraria (0 CEE). \href{{{WEB_URL}/casos/02_38001A00400123_Barranco_del_Infierno.pdf}}{{\underline{{Ver PDF}}}}
\end{{casecard}}
\end{{minipage}}\hfill
\begin{{minipage}}[t]{{0.488\linewidth}}
\begin{{casecard}}{{tealaccent}}{{Barranco del Infierno — Jardines de Ifonche (\texttt{{002400200CS31C}})}}
\includegraphics[width=\linewidth,height=3.9cm,keepaspectratio=false]{{{img_if}}}\\[3pt]
\sffamily\footnotesize
Alojamiento boutique con habitaciones cueva rehabilitadas (174~m\textsuperscript{{2}}, 8,7~m del ENP) sin inscripción en VV ni en Casas Rurales y 0 CEE. \href{{{WEB_URL}/casos/Informe_Corredor_18_EENNPP.pdf}}{{\underline{{Ver resumen}}}}
\end{{casecard}}
\end{{minipage}}
```
"""


def build_latex_personal_page() -> str:
    return r"""```{=latex}
\clearpage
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
  \item \textbf{Valoración del fenómeno territorial:} qué te llamó más la atención al cruzar la expansión satelital 2017--2025 con los casos reales en Barranco del Infierno, Barranco de Erques y Montaña de Guaza.
  \item \textbf{Lección metodológica personal:} por qué el enfoque de doble flujo y la verificación humana a pie de calle marcaron la diferencia frente a la detección automática aislada.
  \item \textbf{Reflexión institucional y ética:} equilibrio entre el derecho de propiedad, la economía rural/turística y la conservación efectiva de los Espacios Naturales Protegidos de Canarias.
  \item \textbf{Líneas futuras personales:} cómo escalarías esta herramienta al resto de la isla o al conjunto del archipiélago canario.
\end{itemize}
\end{tcolorbox}
\vspace{12pt}
\begin{tcolorbox}[enhanced, colback=white!40!personalpink, colframe=personalolive, borderline={1pt}{0pt}{personalolive,dashed}, boxrule=0pt, arc=3pt, height=11.5cm, left=12pt, right=12pt, top=10pt]
\itshape\small\color{personalolive}
[ Espacio reservado para tus conclusiones personales — editar en \texttt{final\_report/chapters/05\_conclusiones\_personales.md} (o el bloque personal en \texttt{build\_final\_report.py}) y recompilar con \texttt{build\_final\_report.py} ]
\end{tcolorbox}
\clearpage
\nopagecolor
```
"""


def prepare_pandoc_markdown(assembled_md: str) -> str:
    """Adapt HTML visual divs inside assembled Markdown to crisp native LaTeX for Pandoc/XeLaTeX."""
    text = assembled_md

    # Replace cover + cover-strip + manual index with native LaTeX cover + real \tableofcontents
    cover_end_marker = "<!-- pagebreak -->"
    idx = text.find(cover_end_marker)
    if idx != -1:
        text = build_latex_cover_block() + "\n" + text[idx:]

    # Replace Highlights chapter HTML cards with native LaTeX 2x2 tcolorbox cards
    hl_start = text.find("# Hallazgos Destacados")
    hl_end = text.find("# Capítulo 1")
    if hl_start != -1 and hl_end != -1:
        text = text[:hl_start] + build_latex_highlights_block() + "\n\\newpage\n\n" + text[hl_end:]

    # Replace El Fraile trio placeholder with native 3-column LaTeX photo strip
    text = text.replace('<div class="fraile-trio"></div>', build_latex_elfraile_trio())

    # Replace Chapter 3 HTML photo pair with native LaTeX minipage cards
    ch3_card_re = re.compile(r'<div class="card-grid">.*?</div>\s*</div>\s*</div>', re.DOTALL)
    text = ch3_card_re.sub(lambda _: build_latex_ch3_cards(), text)

    # Replace web-callout HTML box in Annex IV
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

    # Replace personal-page HTML block with native pink-and-olive LaTeX final page
    pers_re = re.compile(r'<div class="personal-page">.*$', re.DOTALL)
    text = pers_re.sub(lambda _: build_latex_personal_page(), text)

    # Strip remaining HTML wrapper divs used only for web/CSS
    text = re.sub(r'</?div[^>]*>', "", text)

    # Convert pagebreak comments to real LaTeX \newpage
    text = text.replace("<!-- pagebreak -->", "\n```{=latex}\n\\newpage\n```\n")

    # Replace Unicode arrow with math arrow for clean LaTeX rendering
    text = text.replace("→", "$\\rightarrow$").replace("↔", "$\\leftrightarrow$")

    # Keep the 11-column Master Table in Ch. 3.3 crisp with zero column collisions
    text = text.replace(
        "## 3.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP",
        "## 3.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP\n\n```{=latex}\n\\begingroup\\scriptsize\\setlength{\\tabcolsep}{2.6pt}\\renewcommand{\\arraystretch}{1.12}\n```",
    )
    text = text.replace(
        "\\vspace{4pt}\n\\noindent\n\\begin{minipage}[t]{0.488\\linewidth}\n\\begin{casecard}{riskmed}{Barranco del Infierno",
        "\\endgroup\n\\vspace{4pt}\n\\noindent\n\\begin{minipage}[t]{0.488\\linewidth}\n\\begin{casecard}{riskmed}{Barranco del Infierno",
    )

    # Compact Annex III glossary & Annex IV
    text = text.replace(
        "# Anexo III — Glosario de Siglas y Términos Técnicos",
        "# Anexo III — Glosario de Siglas y Términos Técnicos\n\n```{=latex}\n\\begingroup\\scriptsize\\renewcommand{\\arraystretch}{1.04}\n```",
    )
    text = text.replace(
        "# Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico",
        "```{=latex}\n\\endgroup\n```\n\n# Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico\n\n```{=latex}\n\\begingroup\\footnotesize\n```",
    )
    text = text.replace(
        "\\pagecolor{personalpink}",
        "\\endgroup\n\\pagecolor{personalpink}",
    )
    return text


def main() -> int:
    if not PANDOC_EXE.exists():
        raise FileNotFoundError(f"Pandoc not found: {PANDOC_EXE}")
    if not XELATEX_EXE.exists():
        raise FileNotFoundError(f"XeLaTeX not found: {XELATEX_EXE}")

    expanded_md = expand_includes(MASTER_MD)
    assembled_md = REPORT_ROOT / "_assembled_Informe_Final.md"
    assembled_md.write_text(expanded_md, encoding="utf-8")

    pandoc_md = prepare_pandoc_markdown(expanded_md)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    pandoc_md_path = SCRATCH_DIR / "Informe_Final_pandoc.md"
    pandoc_md_path.write_text(pandoc_md, encoding="utf-8")

    cmd = [
        str(PANDOC_EXE),
        str(pandoc_md_path),
        "-o", str(OUT_PDF),
        "--from=markdown+pipe_tables+raw_attribute+fenced_code_blocks+backtick_code_blocks+strikeout+tex_math_dollars",
        f"--pdf-engine={XELATEX_EXE}",
        "-H", str(PREAMBLE_TEX),
        "-V", "geometry:a4paper,top=16mm,bottom=17mm,left=16mm,right=16mm",
        "-V", "fontsize=10pt",
        "--columns=95",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    if res.returncode != 0 or not OUT_PDF.exists() or OUT_PDF.stat().st_size == 0:
        print("STDOUT:\n", res.stdout[-2000:])
        print("STDERR:\n", res.stderr[-3000:])
        raise RuntimeError(f"Pandoc/XeLaTeX build failed (rc={res.returncode})")

    print(f"OK assembled MD: {assembled_md}")
    print(f"OK Pandoc+XeLaTeX PDF: {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
