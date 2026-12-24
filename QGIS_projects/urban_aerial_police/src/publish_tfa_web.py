"""Publish the reworked GitHub Pages landing page for Trabajo_Fin_Asignatura.

Assembles `Tareas/Trabajo_Fin_Asignatura/index.md` as:
  1. Executive hero + 1-click Final Report PDF (Pandoc+XeLaTeX) & Interactive Leaflet Map
  2. Visual Case Directory & Gallery sorted strictly by decreasing Risk Score (90 -> 25)
  3. Full assembled Informe Final web edition (Chapters 1-4 + Annexes I-IV with crisp SVGs)
  4. El Fraile interactive map highlights

Copies all required SVG figures, case thumbnails, and PDFs into the GitHub Pages repo.
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_ROOT = PROJECT_ROOT / "final_report"
GEE_ROOT = Path(r"c:\dev\QGIS-testing\gee_tenerife")
WEB_ROOT = Path(r"C:\dev\Canary-Islands-Land-Classification\Tareas\Trabajo_Fin_Asignatura")
CASOS_DIR = WEB_ROOT / "casos"
ASSETS_DIR = WEB_ROOT / "web_assets"

# 10 verified ENP cases sorted strictly by decreasing Risk Score
CASE_GALLERY = [
    {
        "risk": 90,
        "risk_cls": "risk-90",
        "title": "Casa Martin (Booking.com)",
        "pipeline": "INVERSO",
        "enp": "Montaña de Guaza (borde, 37,8 m)",
        "municipio": "Arona",
        "cla": "SRPA-1",
        "refcat": "38006A00200020",
        "year": "1995 (pos-1994)",
        "tourism": "Sin registro VV (anuncio Booking.com)",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg",
        "thumb_name": "case_01_casa_martin.jpg",
        "pdf": "casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf",
        "summary": "Conjunto de 675 m² en bloque de hormigón visto sin revestir, pintura desconchada y escombros en frente de acceso.",
        "ge3d": "https://earth.google.com/web/@28.037848,-16.685721,150a,260d,35y,0h,45t,0r",
    },
    {
        "risk": 90,
        "risk_cls": "risk-90",
        "title": "Hacienda Lomo Cardón / Vrbo Property",
        "pipeline": "AMBOS FLUJOS",
        "enp": "Barranco del Infierno (RNE, 0,0 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "38001A00400128",
        "year": "1988 (pin Vrbo 2000)",
        "tourism": "Sin registro VV (anuncio Vrbo a 55 m)",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg",
        "thumb_name": "case_02_hacienda_infierno.jpg",
        "pdf": "casos/01_38001A00400128_Barranco_del_Infierno.pdf",
        "summary": "Finca rotulada como agraria que oculta 636 m² de vivienda (incluyendo semisótano de 184 m²) y piscina de 126 m².",
        "ge3d": "https://earth.google.com/web/@28.098737,-16.723901,155a,309d,35y,0h,45t,0r",
    },
    {
        "risk": 90,
        "risk_cls": "risk-90",
        "title": "Camping Montaña Roja / La Tejita OTA",
        "pipeline": "INVERSO",
        "enp": "Montaña Roja (RNE, 0,0 m)",
        "municipio": "Granadilla de Abona",
        "cla": "SRPN",
        "refcat": "38017A00200083",
        "year": "2000 (pos-1994)",
        "tourism": "Sin registro VV (anuncio Despegar)",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": Path(r"C:\Users\tglla\.gemini\antigravity\brain\741fcb3b-4ee5-4184-b92a-4071d79e0136\scratch\ortho_checks\03_la_tejita_mroja.jpg"),
        "thumb_name": "case_03_montana_roja.jpg",
        "pdf": "casos/Informe_Corredor_18_EENNPP.pdf",
        "summary": "Parcela de 40.000 m² declarada como agraria (OCIO HOSTEL. 116 m², bungalows y piscina) dentro de la Reserva Natural Especial.",
        "ge3d": "https://earth.google.com/web/@28.033358,-16.558365,150a,260d,35y,0h,45t,0r",
    },
    {
        "risk": 85,
        "risk_cls": "risk-85",
        "title": "Villa Diana (Lomo Cardón)",
        "pipeline": "DIRECTO",
        "enp": "Barranco del Infierno (RNE, 0,0 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "38001A00400123",
        "year": "1987",
        "tourism": "Anuncio comercial y 5 VV cercanas",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A00400123_streetview.jpg",
        "thumb_name": "case_04_villa_diana.jpg",
        "pdf": "casos/02_38001A00400123_Barranco_del_Infierno.pdf",
        "summary": "Edificación bajo uso agrario con 344 m² de vivienda y piscina de 46,5 m² oculta tras muro elevado y barrera de acceso.",
        "ge3d": "https://earth.google.com/web/@28.096660,-16.724309,150a,280d,35y,0h,45t,0r",
    },
    {
        "risk": 80,
        "risk_cls": "risk-80",
        "title": "Tenplata / Templata",
        "pipeline": "INVERSO",
        "enp": "Barranco de Erques (PP, 0,0 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "38001A01100082",
        "year": "2002 (pos-1994)",
        "tourism": "VV A-38-4-0003832 (en P.96) + 4 pines OTA",
        "cee": "SIN CEE P.82 (P.96: G)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/img/38001A01100082_cotejo_fachada.jpg",
        "thumb_name": "case_05_tenplata.jpg",
        "pdf": "casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf",
        "summary": "Cotejo visual demuestra que la casa alquilada es de 2002 en suelo agrario (108 m² vivienda + porche metálico sin catastrar).",
        "ge3d": "https://earth.google.com/web/@28.161671,-16.779760,150a,260d,35y,0h,45t,0r",
    },
    {
        "risk": 80,
        "risk_cls": "risk-80",
        "title": "Ampliación sin catastrar (358 m²)",
        "pipeline": "DIRECTO",
        "enp": "Montaña de Guaza (MN, 0,0 m)",
        "municipio": "Arona",
        "cla": "SRPN-1",
        "refcat": "38006A00200016",
        "year": "1990 (+ ala no catastrada)",
        "tourism": "Sin actividad turística",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38006A00200016_vista_3d.jpg",
        "thumb_name": "case_06_guaza_wing.jpg",
        "pdf": "casos/04_38006A00200016_Montana_de_Guaza.pdf",
        "summary": "Núcleo residencial de 117 m² al que se adosa una gran ala de cubierta de teja de 358 m² ausente en Catastro.",
        "ge3d": "https://earth.google.com/web/@28.037790,-16.693112,150a,280d,35y,0h,45t,0r",
    },
    {
        "risk": 80,
        "risk_cls": "risk-80",
        "title": "Finca residencial con piscina",
        "pipeline": "DIRECTO",
        "enp": "Barranco de Erques (PP, 0,0 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "38001A01100074",
        "year": "1993",
        "tourism": "Sin actividad turística",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/img/38001A01100074_vista_3d.jpg",
        "thumb_name": "case_07_erques_piscina.jpg",
        "pdf": "casos/03_38001A01100074_Barranco_de_Erques.pdf",
        "summary": "Tres volúmenes residenciales (65 m² vivienda + 31 m² deportivo / 12,9 m² agua) declarados como agrarios entre plataneras.",
        "ge3d": "https://earth.google.com/web/@28.160404,-16.781586,150a,280d,35y,0h,45t,0r",
    },
    {
        "risk": 35,
        "risk_cls": "risk-35",
        "title": "Jardines de Ifonche (Habitaciones Cueva)",
        "pipeline": "INVERSO",
        "enp": "Barranco del Infierno (borde, 8,7 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "002400200CS31C",
        "year": "1900",
        "tourism": "0 registros en VV y 0 en Casas Rurales",
        "cee": "SIN CEE (0)",
        "cee_ok": False,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_vv_audit/media/barranco_del_infierno/barranco_del_infierno_01_jardines_de_ifonche_place_0.jpg",
        "thumb_name": "case_08_ifonche.jpg",
        "pdf": "casos/Informe_Corredor_18_EENNPP.pdf",
        "summary": "Alojamiento boutique con habitaciones cueva rehabilitadas (174 m², web propia) sin inscripción en VV ni en Extrahoteleros.",
        "ge3d": "https://earth.google.com/web/@28.117488,-16.687166,150a,260d,35y,0h,45t,0r",
    },
    {
        "risk": 30,
        "risk_cls": "risk-30",
        "title": "VV A-38-4-0009267 (C/ La Pedrera 40)",
        "pipeline": "INVERSO",
        "enp": "Barranco de Erques (42,6 m fuera)",
        "municipio": "Adeje",
        "cla": "SRPT-1",
        "refcat": "38001A01100444",
        "year": "1999",
        "tourism": "Inscrita oficialmente (6 plazas)",
        "cee": "CEE VIGENTE (D)",
        "cee_ok": True,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_vv_audit/media/barranco_de_erques/barranco_de_erques_07_vv_a_38_4_0009267_calle_la_p_sv.jpg",
        "thumb_name": "case_09_pedrera40.jpg",
        "pdf": "casos/Informe_Piloto_Barranco_de_Erques.pdf",
        "summary": "Vivienda unifamiliar acabada (274 m²) fuera del límite protegido; cuenta con CEE #204056 (letra D, vigente 2019–2029).",
        "ge3d": "https://earth.google.com/web/@28.164450,-16.763694,150a,260d,35y,0h,45t,0r",
    },
    {
        "risk": 25,
        "risk_cls": "risk-25",
        "title": "Gestión Inmobiliaria Elodiaz S.L.",
        "pipeline": "INVERSO",
        "enp": "Barranco de Erques (PP, 0,0 m)",
        "municipio": "Adeje",
        "cla": "SRPN",
        "refcat": "002000400CS21E",
        "year": "1981",
        "tourism": "Inscrita VV-38-4-0095936 (5 plazas)",
        "cee": "CEE VIGENTE (E)",
        "cee_ok": True,
        "thumb_src": PROJECT_ROOT / "coastal_corridor/enp_vv_audit/media/barranco_de_erques/barranco_de_erques_08_gestion_inmobiliaria_elodiaz_sv.jpg",
        "thumb_name": "case_10_elodiaz.jpg",
        "pdf": "casos/Informe_Piloto_Barranco_de_Erques.pdf",
        "summary": "Edificio residencial anterior a 1994 en división horizontal (2 unidades, 328 m²); 2 CEE vigentes (#355913, 2024–2034).",
        "ge3d": "https://earth.google.com/web/@28.157066,-16.793277,150a,260d,35y,0h,45t,0r",
    },
]


def copy_assets() -> None:
    CASOS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Copy all PDFs
    shutil.copy2(REPORT_ROOT / "Informe_Final_Policia_Aerea_del_Suelo.pdf", CASOS_DIR)
    for src_dir in (
        PROJECT_ROOT / "coastal_corridor/enp_44_reportajes/pdf",
        PROJECT_ROOT / "coastal_corridor/enp_vv_reportajes/pdf",
    ):
        for pdf in src_dir.glob("*.pdf"):
            shutil.copy2(pdf, CASOS_DIR / pdf.name)

    # Copy SVG figures + GEE expansion image + El Fraile PoC
    for svg in (REPORT_ROOT / "figures").glob("*.svg"):
        shutil.copy2(svg, ASSETS_DIR / svg.name)
    shutil.copy2(GEE_ROOT / "tenerife_urban_expansion_2017_2025.png", ASSETS_DIR / "tenerife_urban_expansion_2017_2025.png")
    shutil.copy2(PROJECT_ROOT / "PoC_Arona_ElFraile_Catastro_SR.png", ASSETS_DIR / "PoC_Arona_ElFraile_Catastro_SR.png")
    shutil.copy2(REPORT_ROOT / "figures/fig_elfraile_pool_002200800CS30B.jpg", ASSETS_DIR / "fig_elfraile_pool_002200800CS30B.jpg")
    shutil.copy2(REPORT_ROOT / "figures/fig_elfraile_reparcelacion.jpg", ASSETS_DIR / "fig_elfraile_reparcelacion.jpg")
    shutil.copy2(PROJECT_ROOT / "vlm_cards_ctx/det_0026.jpg", ASSETS_DIR / "elfraile_det_0026.jpg")
    shutil.copy2(PROJECT_ROOT / "vlm_cards_ctx/det_0093.jpg", ASSETS_DIR / "elfraile_det_0093.jpg")

    # Copy case thumbnails
    for c in CASE_GALLERY:
        if c["thumb_src"].exists():
            shutil.copy2(c["thumb_src"], ASSETS_DIR / c["thumb_name"])


def clean_chapter_for_web(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8")
    # Rebase image references to web_assets/
    text = re.sub(r"!\[([^\]]*)\]\([^)]*?/([^/)]+\.(?:svg|png|jpg))\)", r"![\1](web_assets/\2)", text)
    # Strip PDF-only pagebreaks and HTML card pairs already covered by the gallery
    text = text.replace("<!-- pagebreak -->", "")
    text = re.sub(r'<div class="card-grid">.*?</div>\s*</div>\s*</div>', "", text, flags=re.DOTALL)
    text = re.sub(r'<div class="web-callout">.*?</div>', "", text, flags=re.DOTALL)
    text = re.sub(r"</?div[^>]*>", "", text)
    # Use relative links for casos/ PDFs on the web page
    text = text.replace(
        "https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/",
        "casos/",
    )
    return text.strip()


def build_gallery_html() -> str:
    anchor_map = {
        "38006A00200020": "hl-casamartin",
        "38001A00400128": "hl-hacienda",
        "38001A01100082": "hl-tenplata",
        "38006A00200016": "hl-guaza",
        "002400200CS31C": "hl-ifonche",
    }
    cards = []
    for i, c in enumerate(CASE_GALLERY, start=1):
        cee_cls = "badge-ok" if c["cee_ok"] else "badge-no"
        aid = f' id="{anchor_map[c["refcat"]]}"' if c["refcat"] in anchor_map else ""
        cards.append(
            f'<div class="uap-card"{aid}>'
            f'  <div class="uap-head {c["risk_cls"]}">'
            f'    <span>#{i} · {c["title"]}</span>'
            f'    <span class="uap-score">Riesgo {c["risk"]}</span>'
            f'  </div>'
            f'  <img src="web_assets/{c["thumb_name"]}" alt="{c["title"]}" loading="lazy"/>'
            f'  <div class="uap-body">'
            f'    <div class="uap-badges">'
            f'      <span class="{cee_cls}">{c["cee"]}</span>'
            f'      <span class="badge-cla">{c["cla"]}</span>'
            f'    </div>'
            f'    <div class="uap-meta"><strong>{c["enp"]}</strong> · {c["municipio"]}<br/>Ref. <code>{c["refcat"]}</code> · Año <strong>{c["year"]}</strong> · {c["tourism"]}</div>'
            f'    <p>{c["summary"]}</p>'
            f'    <div class="uap-links">'
            f'      <a class="btn-pdf" href="{c["pdf"]}">Dosier PDF</a>'
            f'      <a class="btn-ge" href="{c["ge3d"]}" target="_blank" rel="noopener">Google Earth 3D</a>'
            f'    </div>'
            f'  </div>'
            f'</div>'
        )
    # Append the 3 El Fraile highlight cards with anchors (single property per card, no duplicate photos later)
    fraile_extras = [
        ("hl-alberca", "risk-30", "El Fraile · Piscina «alberca» orgánica", "fig_elfraile_pool_002200800CS30B.jpg", "SRPA-1", "002200800CS30B", "1997", "Piscina recreativa orgánica (20,3 m², floors=0) fusionada en Catastro con vivienda de 184 m² en Estrella del Sur."),
        ("hl-reparcelacion", "risk-80", "Estrella del Sur · Parcelaciones informales", "fig_elfraile_reparcelacion.jpg", "SRPA-1", "38006A00400359 / 00358", "Indivisas", "Fincas rústicas de 4.846 a 16.146 m² divididas de facto con calles pavimentadas, chalets y piscinas sin segregación legal."),
        ("hl-caravanas", "risk-85", "El Fraile · Parque de caravanas y bungalows", "elfraile_det_0026.jpg", "SRPA-1", "38006A00400280", "16.464 m²", "Asentamiento informal denso con 32 viviendas/bungalows sin catastrar (4.150,1 m²) ausente de Catastro."),
    ]
    for fid, rcls, title, imgf, cla, refc, yr, desc in fraile_extras:
        cards.append(
            f'<div class="uap-card" id="{fid}">'
            f'  <div class="uap-head {rcls}"><span>{title}</span><span class="uap-score">El Fraile</span></div>'
            f'  <img src="web_assets/{imgf}" alt="{title}" loading="lazy"/>'
            f'  <div class="uap-body">'
            f'    <div class="uap-badges"><span class="badge-cla">{cla}</span></div>'
            f'    <div class="uap-meta"><strong>El Fraile</strong> · Arona<br/>Ref. <code>{refc}</code> · <strong>{yr}</strong></div>'
            f'    <p>{desc}</p>'
            f'    <div class="uap-links"><a class="btn-pdf" href="map.html">Ver en Mapa Interactivo</a></div>'
            f'  </div>'
            f'</div>'
        )
    return '<div class="uap-grid">\n' + "\n".join(cards) + "\n</div>"


def main() -> int:
    copy_assets()

    style_block = """<style>
.uap-hero { background: linear-gradient(135deg, #1B365D 0%, #0F766E 100%); color: #fff; padding: 22px 24px; border-radius: 8px; margin-bottom: 18px; }
.uap-hero h1 { color: #fff; border: none; margin: 0 0 6px 0; font-size: 1.75rem; }
.uap-hero p { color: #E2E8F0; margin: 0 0 14px 0; font-size: 0.98rem; }
.uap-cta-row { display: flex; flex-wrap: wrap; gap: 10px; }
.uap-cta { display: inline-block; padding: 9px 14px; border-radius: 5px; font-weight: 600; font-size: 0.9rem; text-decoration: none !important; }
.uap-cta-primary { background: #F59E0B; color: #0F172A !important; }
.uap-cta-sec { background: rgba(255,255,255,0.16); color: #fff !important; border: 1px solid rgba(255,255,255,0.35); }
.uap-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 16px; margin: 16px 0 24px 0; }
.uap-card { border: 1px solid #CBD5E1; border-radius: 7px; overflow: hidden; background: #fff; box-shadow: 0 2px 6px rgba(15,23,42,0.06); display: flex; flex-direction: column; }
.uap-head { color: #fff; padding: 8px 11px; font-weight: 700; font-size: 0.88rem; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.risk-90 { background: #B91C1C; }
.risk-85 { background: #C2410C; }
.risk-80 { background: #B45309; }
.risk-35 { background: #0F766E; }
.risk-30, .risk-25 { background: #334155; }
.uap-score { background: rgba(255,255,255,0.22); padding: 2px 7px; border-radius: 10px; font-size: 0.78rem; white-space: nowrap; }
.uap-card img { width: 100%; height: 185px; object-fit: cover; display: block; border-bottom: 1px solid #E2E8F0; }
.uap-body { padding: 10px 12px 12px 12px; display: flex; flex-direction: column; flex: 1; font-size: 0.86rem; line-height: 1.42; }
.uap-badges { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 7px; }
.uap-badges span { font-size: 0.73rem; font-weight: 700; padding: 2px 6px; border-radius: 4px; }
.badge-pipe { background: #E0F2FE; color: #0369A1; }
.badge-cla { background: #F1F5F9; color: #334155; }
.badge-no { background: #FEE2E2; color: #B91C1C; }
.badge-ok { background: #DCFCE7; color: #166534; }
.uap-meta { color: #334155; font-size: 0.82rem; margin-bottom: 6px; }
.uap-body p { margin: 0 0 10px 0; color: #1F2937; flex: 1; }
.uap-links { display: flex; gap: 8px; margin-top: auto; }
.uap-links a { font-size: 0.8rem; font-weight: 600; padding: 5px 10px; border-radius: 4px; text-decoration: none !important; }
.btn-pdf { background: #1B365D; color: #fff !important; }
.btn-ge { background: #F1F5F9; color: #1B365D !important; border: 1px solid #CBD5E1; }
.uap-toc { background: #F8FAFC; border: 1px solid #CBD5E1; border-left: 4px solid #1B365D; padding: 12px 16px; border-radius: 4px; margin-bottom: 18px; }
</style>"""

    ch1 = clean_chapter_for_web(REPORT_ROOT / "chapters/01_introduccion_presion_territorial.md")
    ch2 = clean_chapter_for_web(REPORT_ROOT / "chapters/02_metodologia_doble_flujo.md")
    ch2b = clean_chapter_for_web(REPORT_ROOT / "chapters/02b_piloto_el_fraile.md").replace("web_assets/det_0093.jpg", "web_assets/elfraile_det_0093.jpg")
    ch3 = clean_chapter_for_web(REPORT_ROOT / "chapters/03_resultados_corredor_costero.md")
    ch4 = clean_chapter_for_web(REPORT_ROOT / "chapters/04_conclusiones_y_recomendaciones.md")
    a1 = clean_chapter_for_web(REPORT_ROOT / "annexes/A1_clasificacion_alojamientos_y_estadisticas.md")
    a2 = clean_chapter_for_web(REPORT_ROOT / "annexes/A2_logica_indice_riesgo.md")
    a3 = clean_chapter_for_web(REPORT_ROOT / "annexes/A3_glosario.md")
    a4 = clean_chapter_for_web(REPORT_ROOT / "annexes/A4_bibliografia_y_tecnologias.md")

    index_md = f"""{style_block}

<div class="uap-hero">
  <h1>Policía Aérea del Suelo — Corredor Costero Sur y Oeste de Tenerife</h1>
  <p>Auditoría territorial asistida de edificaciones y alojamientos turísticos en Suelo Rústico (208,3 km²) y 18 Espacios Naturales Protegidos mediante doble flujo (Directo + Inverso) y cruce contra el Registro Oficial de CEE de Canarias.</p>
  <div class="uap-cta-row">
    <a class="uap-cta uap-cta-primary" href="casos/Informe_Final_Policia_Aerea_del_Suelo.pdf">Descargar Informe Final Completo (PDF · LaTeX)</a>
    <a class="uap-cta uap-cta-sec" href="#galeria-casos">Galería de Casos por Riesgo</a>
    <a class="uap-cta uap-cta-sec" href="map.html">Mapa Interactivo El Fraile (Leaflet)</a>
    <a class="uap-cta uap-cta-sec" href="casos/Informe_Corredor_18_EENNPP.pdf">Resumen 18 EENNPP (PDF)</a>
  </div>
</div>

<div class="uap-toc" markdown="1">
**Navegación rápida:** [Galería de Casos por Riesgo](#galeria-casos) · [Cap. 1 Introducción](#capítulo-1--introducción-expansión-urbana-y-presión-sobre-el-suelo-rústico-y-los-eennpp) · [Cap. 2 Metodología](#capítulo-2--metodología-de-doble-flujo-directo-e-inverso) · [Cap. 3 Resultados](#capítulo-3--resultados-consolidados-del-corredor-costero) · [Cap. 4 Conclusiones](#capítulo-4--conclusiones-operativas-y-recomendaciones) · [Anexo I Alojamientos](#anexo-i--clasificación-de-alojamientos-turísticos-y-estadísticas-por-clase-de-suelo-srxx) · [Anexo II Riesgo](#anexo-ii--lógica-del-índice-de-riesgo-territorial-0100) · [Anexo III Glosario](#anexo-iii--glosario-de-siglas-y-términos-técnicos) · [Anexo IV Bibliografía](#anexo-iv--marco-normativo-bibliografía-y-stack-tecnológico) · [Volver al índice principal](../../index.md)
</div>

## Directorio y Galería de Casos Verificados (Ordenados por Riesgo Decreciente) {{#galeria-casos}}

Los **10 casos verificados** en Espacios Naturales Protegidos del corredor costero Sur y Oeste (Directo + Inverso), ordenados de mayor a menor índice de riesgo (`90 → 25`), con descarga directa de su dosier PDF y acceso en 1 clic a Google Earth 3D.

{build_gallery_html()}

---

{ch1}

---

{ch2}

---

{ch2b}

---

{ch3}

---

{ch4}

---

{a1}

---

{a2}

---

{a3}

---

{a4}

---

## Mapa Interactivo del Piloto El Fraile (Arona)

- **[Abrir Mapa Interactivo (Leaflet)](map.html)** *(ortofoto GRAFCAN, 191 detecciones Stage 3 VLM Gemini v3: 67 viviendas, 61 almacenes, 63 FPs filtrados; 4,5× separación por piscina/jacuzzi en 25 m)*
- **[Código fuente del proyecto (`QGIS-testing`)](https://github.com/canarionyc/QGIS-testing/tree/main/QGIS_projects/urban_aerial_police)**
"""

    out_idx = WEB_ROOT / "index.md"
    out_idx.write_text(index_md, encoding="utf-8")
    print(f"OK rebuilt web landing page: {out_idx} ({out_idx.stat().st_size:,} bytes)")
    print(f"OK assets in {ASSETS_DIR}: {len(list(ASSETS_DIR.iterdir()))} files")
    print(f"OK PDFs in {CASOS_DIR}: {len(list(CASOS_DIR.glob('*.pdf')))} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
