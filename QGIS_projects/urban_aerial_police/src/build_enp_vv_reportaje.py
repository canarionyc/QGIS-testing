"""Build Spanish institutional dossier & A4 PDF for Reversed ENP Vacation-Home Audit cases.

Outputs:
  coastal_corridor/enp_vv_reportajes/01_38001A01100082_Tenplata_Barranco_de_Erques.md
  coastal_corridor/enp_vv_reportajes/pdf/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf
  coastal_corridor/enp_vv_reportajes/Informe_Piloto_Barranco_de_Erques.md

Zero technical jargon in visible Spanish text. Reuses render_3d_card (PyVista 1:1 terrain)
and render_reportajes_pdf (headless Edge A4 PDF with hero 3D Page 1 layout).
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import sys
from typing import List, Tuple

import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import Point

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_enp44_dossiers import (  # noqa: E402
    BUILDINGPART_GMLS,
    MASTER_VRT,
    _iter_polygons,
    get_font,
    render_3d_card,
)
from build_spanish_reportajes import draw_outline_pil, draw_scale_and_north  # noqa: E402
import render_reportajes_pdf as pdf_renderer  # noqa: E402


PROJECT_ROOT = SCRIPT_DIR.parent
CORRIDOR_DIR = PROJECT_ROOT / "coastal_corridor"
OUT_DIR = CORRIDOR_DIR / "enp_vv_reportajes"
IMG_DIR = OUT_DIR / "img"
PDF_DIR = OUT_DIR / "pdf"
DEM_CACHE = CORRIDOR_DIR / "enp_44_dossiers" / "dem_cache"
AUDIT_MEDIA = CORRIDOR_DIR / "enp_vv_audit" / "media" / "barranco_de_erques"
ADEJE_CAT = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data\tenerife_coast\38001_adeje\catastro\adeje_Catastro_4083.gpkg")


def load_building_parts_for_ref(refcat: str, codmun: str = "38001") -> List[Tuple]:
    gml = BUILDINGPART_GMLS[codmun]
    bp = gpd.read_file(gml)
    if bp.crs is None or bp.crs.to_epsg() != 32628:
        bp = bp.to_crs("EPSG:32628")
    col = "localId" if "localId" in bp.columns else bp.columns[0]
    m = bp[bp[col].astype(str).str.contains(refcat, na=False)]
    parts = []
    for _, r in m.iterrows():
        fl = 1
        if "numberOfFloorsAboveGround" in r.index and r["numberOfFloorsAboveGround"] is not None:
            try:
                fl = max(1, int(float(str(r["numberOfFloorsAboveGround"]))))
            except ValueError:
                fl = 1
        for pg in _iter_polygons(r.geometry):
            parts.append((pg, fl))
    return parts


def render_aerial_card(
    vrt_src: rasterio.DatasetReader,
    cx: float,
    cy: float,
    span_m: float,
    blds_32628: gpd.GeoDataFrame,
    parcels_32628: gpd.GeoDataFrame,
    highlight_ref: str,
    secondary_refs: List[str],
    out_jpg: Path,
    bar_m: int,
    pins: List[Tuple[float, float, str, Tuple[int, int, int]]] | None = None,
) -> None:
    size = 960
    win = from_bounds(cx - span_m, cy - span_m, cx + span_m, cy + span_m, vrt_src.transform)
    arr = vrt_src.read([1, 2, 3], window=win, boundless=True, fill_value=0)
    rgb = np.transpose(arr, (1, 2, 0)).astype(np.uint8)
    img = Image.fromarray(rgb).resize((size, size), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(img)

    def w2p(x: float, y: float) -> Tuple[int, int]:
        px = int(round((x - (cx - span_m)) / (2.0 * span_m) * size))
        py = int(round(((cy + span_m) - y) / (2.0 * span_m) * size))
        return px, py

    box = Point(cx, cy).buffer(span_m)
    p_clip = parcels_32628[parcels_32628.geometry.intersects(box)]
    for _, r in p_clip.iterrows():
        draw_outline_pil(draw, r.geometry, w2p, (250, 204, 21), 2)

    b_clip = blds_32628[blds_32628.geometry.intersects(box)]
    for _, r in b_clip.iterrows():
        ref = str(r.get("reference") or "")
        if ref == highlight_ref:
            draw_outline_pil(draw, r.geometry, w2p, (239, 68, 68), 4)
        elif ref in secondary_refs:
            draw_outline_pil(draw, r.geometry, w2p, (56, 189, 248), 3)
        else:
            draw_outline_pil(draw, r.geometry, w2p, (226, 232, 240), 2)

    if pins:
        font = get_font(16)
        for px_w, py_w, lbl, col in pins:
            px, py = w2p(px_w, py_w)
            draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=col, outline=(255, 255, 255), width=2)
            # Dark backing pill for readable label
            tw = len(lbl) * 9 + 12
            draw.rectangle((px + 10, py - 12, px + 10 + tw, py + 12), fill=(15, 23, 42))
            draw.text((px + 15, py - 9), lbl, fill=(255, 255, 255), font=font)

    draw_scale_and_north(draw, size, size, span_m * 2.0, bar_m=bar_m)
    img.save(out_jpg, quality=92)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    ref_main = "38001A01100082"
    ref_sec = ["38001A01100096", "38001A01100599"]

    blds = gpd.read_file(ADEJE_CAT, layer="buildings").to_crs("EPSG:32628")
    parcels = gpd.read_file(ADEJE_CAT, layer="cadastral_parcels").to_crs("EPSG:32628")

    b_main = blds[blds["reference"] == ref_main].iloc[0]
    cx, cy = float(b_main.geometry.centroid.x), float(b_main.geometry.centroid.y)
    pt_wgs = gpd.GeoSeries([b_main.geometry.centroid], crs="EPSG:32628").to_crs("EPSG:4326").iloc[0]
    lat, lon = float(pt_wgs.y), float(pt_wgs.x)

    # Pin locations for context map
    p_082 = gpd.GeoSeries([Point(-16.7797604, 28.1616707)], crs="EPSG:4326").to_crs("EPSG:32628").iloc[0]
    p_096 = gpd.GeoSeries([Point(-16.7791809, 28.1621226)], crs="EPSG:4326").to_crs("EPSG:32628").iloc[0]
    p_vv = gpd.GeoSeries([Point(-16.778813, 28.161974)], crs="EPSG:4326").to_crs("EPSG:32628").iloc[0]

    parts = load_building_parts_for_ref(ref_main, "38001")
    if not parts:
        parts = [(pg, 1) for pg in _iter_polygons(b_main.geometry)]

    img_3d = IMG_DIR / f"{ref_main}_vista_3d.jpg"
    img_det = IMG_DIR / f"{ref_main}_aerea_detalle.jpg"
    img_ctx = IMG_DIR / f"{ref_main}_contexto.jpg"
    img_sv = IMG_DIR / f"{ref_main}_calle_sv.jpg"
    img_ext = IMG_DIR / f"{ref_main}_anuncio_ext.jpg"
    img_annex = IMG_DIR / f"{ref_main}_anuncio_anexo.jpg"

    with rasterio.open(MASTER_VRT) as vrt_src:
        render_3d_card(
            vrt_src=vrt_src,
            cx=cx,
            cy=cy,
            parts=parts,
            pool_polys=[],
            ext_polys=[],
            dem_cache=DEM_CACHE,
            out_jpg=img_3d,
            banner_line1=f"Ref. {ref_main} - Tenplata (Barranco de Erques, Adeje)",
            banner_line2="Suelo Rustico de Proteccion Natural (SRPN) | Construida en 2002 (pos-Ley 12/1994)",
            cam_azimuth_deg=325.0,
        )
        render_aerial_card(
            vrt_src=vrt_src,
            cx=cx,
            cy=cy,
            span_m=42.0,
            blds_32628=blds,
            parcels_32628=parcels,
            highlight_ref=ref_main,
            secondary_refs=ref_sec,
            out_jpg=img_det,
            bar_m=10,
            pins=[(p_082.x, p_082.y, "Anuncio Tenplata", (239, 68, 68))],
        )
        render_aerial_card(
            vrt_src=vrt_src,
            cx=(cx + p_096.x) / 2.0,
            cy=(cy + p_096.y) / 2.0,
            span_m=120.0,
            blds_32628=blds,
            parcels_32628=parcels,
            highlight_ref=ref_main,
            secondary_refs=ref_sec,
            out_jpg=img_ctx,
            bar_m=25,
            pins=[
                (p_082.x, p_082.y, "Parcela 82 (2002)", (239, 68, 68)),
                (p_096.x, p_096.y, "Pin mapa (P.96, 1989)", (56, 189, 248)),
                (p_vv.x, p_vv.y, "Registro VV (Templata)", (34, 197, 94)),
            ],
        )

    # Copy visually verified exterior photos (Street View 2026-06 + listing exterior & unmapped porch)
    shutil.copy2(AUDIT_MEDIA / "barranco_de_erques_04_tenplata_sv.jpg", img_sv)
    shutil.copy2(AUDIT_MEDIA / "barranco_de_erques_01_tenplata_place_0.jpg", img_ext)
    shutil.copy2(AUDIT_MEDIA / "barranco_de_erques_01_tenplata_place_5.jpg", img_annex)

    # Build side-by-side comparison plate (Street View 2026-06 vs Google Maps listing exterior)
    im_sv = Image.open(img_sv).convert("RGB")
    im_ex = Image.open(img_ext).convert("RGB")
    h_target = 420
    im_sv_r = im_sv.resize((int(im_sv.width * h_target / im_sv.height), h_target), Image.Resampling.LANCZOS)
    im_ex_r = im_ex.resize((int(im_ex.width * h_target / im_ex.height), h_target), Image.Resampling.LANCZOS)
    gap = 12
    hdr = 30
    comp = Image.new("RGB", (im_sv_r.width + im_ex_r.width + gap, h_target + hdr), (248, 250, 252))
    dcomp = ImageDraw.Draw(comp)
    f_hdr = get_font(15)
    dcomp.rectangle((0, 0, im_sv_r.width, hdr), fill=(27, 54, 93))
    dcomp.text((10, 6), "Vista a pie de calle (junio 2026) — Parcela 82", fill=(255, 255, 255), font=f_hdr)
    dcomp.rectangle((im_sv_r.width + gap, 0, comp.width, hdr), fill=(154, 52, 18))
    dcomp.text((im_sv_r.width + gap + 10, 6), "Fotografia publicada en el anuncio (Tenplata)", fill=(255, 255, 255), font=f_hdr)
    comp.paste(im_sv_r, (0, hdr))
    comp.paste(im_ex_r, (im_sv_r.width + gap, hdr))
    img_comp = IMG_DIR / f"{ref_main}_cotejo_fachada.jpg"
    comp.save(img_comp, quality=92)

    # Write Spanish Institutional Markdown Dossier (ZERO tech jargon)
    md_filename = f"01_{ref_main}_Tenplata_Barranco_de_Erques.md"
    md_path = OUT_DIR / md_filename
    ge3d_url = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},150a,260d,35y,0h,45t,0r"
    sv_url = f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=28.161671,-16.779760"
    idcan_url = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    cat_url = f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={ref_main}"

    md_text = f"""# Informe Territorial — `{ref_main}` (Caso *Tenplata*)
## Vivienda vacacional de 2002 declarada como agraria en Barranco de Erques

![Vista 3D de {ref_main}](img/{img_3d.name})
*Modelo topográfico con volumetría catastral de la finca verificada (Parcela 82, escala real 1:1).* [Abrir vista fotogramétrica interactiva en Google Earth]({ge3d_url}).

[Abrir en Google Earth 3D]({ge3d_url}) | [Ver a pie de calle (Street View)]({sv_url}) | [Abrir en IDECanarias]({idcan_url}) | [Ficha de Catastro]({cat_url}) | [Volver al resumen piloto](Informe_Piloto_Barranco_de_Erques.md)

---

## 1. Ficha Territorial y Jurídica

| Campo | Dato registrado |
| :--- | :--- |
| **Referencia catastral verificada** | `{ref_main}` (anuncio vinculado también a entorno de `38001A01100096`) |
| **Espacio Natural Protegido** | Barranco de Erques (Paisaje Protegido, código `T-30`) |
| **Municipio** | Adeje |
| **Clasificación del suelo** | Suelo Rústico de Protección Natural (`SRPN`) |
| **Dirección catastral** | DS RICASA Polígono 11 Parcela 82 PUNTA RISCO. 38678 ADEJE (S.C. TENERIFE) |
| **Año de construcción** | **2002** (posterior a la Ley 12/1994 de Espacios Naturales de Canarias) |
| **Superficie construida oficial** | 141 m² (vivienda 108 m², almacén 23 m², depósitos 6 m², soportal 4 m²) |
| **Registro General Turístico** | Inscrita como **`Templata`** (`A-38-4-0003832`, 4 plazas, `C/ Pasos Largos Nº10, Puerta A`) |
| **Registro Oficial de CEE (Canarias)** | **`38001A01100082`: 0 certificados inscritos** (`38001A01100096` consta con CEE `#398765`, letra **`G`**, `08/09/2025`, `C/ Pasos Largos 10`) |

## 2. Resumen Ejecutivo

Edificación residencial con cubierta inclinada de teja levantada en **2002** —ocho años después de la declaración legal de los Espacios Naturales de Canarias (Ley 12/1994)— dentro del **Paisaje Protegido del Barranco de Erques** (`SRPN`). Aunque carece de piscina y pasó inadvertida en la detección previa centrada en construcciones sin cartografiar, el cruce inverso desde los portales turísticos y el cotejo fotográfico confirman que se comercializa activamente como alquiler vacacional (**«Tenplata - Holiday Home»**). La vivienda figura en Catastro con uso dominante **Agrario**, pese a contener 108 m² de vivienda y un porche anexo de cubierta metálica en el patio sur sin reflejo en la huella catastral.

## 3. Contraste Catastral y Desajuste de Localización

El caso ilustra un desajuste habitual entre el registro turístico, los mapas comerciales y la realidad parcelaria:

- **Inmueble verificado físicamente (`38001A01100082`, 2002):** Los tres anuncios de portales de reserva sitúan su marcador a 7,3 m de esta parcela, cuya fachada de mortero claro con cantos rodados incrustados, cubierta de teja y palmera coincide exactamente con la fotografía publicada del alojamiento.
- **Parcela vecina donde cae el marcador general (`38001A01100096`, 1989):** El marcador principal de Google Maps y la geolocalización aproximada del Registro Turístico (`Templata`, `A-38-4-0003832`) se proyectan entre 76 m y 99 m al noreste, junto a una finca agraria de 1989 (`158 m²`, con `101 m²` de vivienda) y un invernadero/anexo construido en **2006** (`38001A01100599`).

| Uso de la unidad (38001A01100082) | Planta | Superficie (m²) | Tipología catastral |
| :--- | :--- | ---: | :--- |
| VIVIENDA | 00 | 108 | VIVIENDA UNIFAMILIAR |
| ALMACÉN | 00 | 23 | ANEJOS DE VIVIENDA Y LOCALES |
| DEPÓSITOS | 00 | 6 | DEPÓSITOS |
| SOPORTAL 50% | 00 | 4 | PORCHE / SOPORTAL |

## 4. Actividad Turística y Verificación de Habitabilidad

- **Registro oficial (Gobierno de Canarias):** Inscripción `A-38-4-0003832` bajo la denominación **`Templata`** (variación ortográfica *m/n*), 4 plazas, con dirección declarada `C/ Pasos Largos Nº10, Puerta A` (Tijoco Bajo).
- **Anuncios activos localizados:** Cuatro fichas convergentes en Google Maps y portales internacionales (`Tenplata` / `Tenplata - Holiday Home`), sin piscina ni instalaciones deportivas.
- **Registro Oficial de Certificados de Eficiencia Energética (Gobierno de Canarias):** El cotejo directo contra el Registro Autonómico confirma que la edificación verificada de 2002 (`38001A01100082`) **carece de Certificado de Eficiencia Energética inscrito (0 registros)**, mientras que el certificado **`#398765`** (calificación **`G`**, registrado el `08/09/2025` en `C/ Pasos Largos Nº 10`) figura asociado a la parcela vecina `38001A01100096` (1989). Las fotografías del anuncio muestran además un **anexo cubierto con chapa metálica** junto al patio sin reflejo catastral y corrales con ganado en la finca colindante, reforzando la necesidad de comprobar la correspondencia exacta de la parcela explotada, la cédula de habitabilidad y el cumplimiento del *RD 390/2021* y el *Decreto 113/2015*.

## 5. Galería Fotográfica Multiescala

### A. Cotejo directo: vista a pie de calle (junio 2026) frente a fotografía del anuncio
![Cotejo visual de fachada de {ref_main}](img/{img_comp.name})
*Izquierda: captura a pie de calle de junio de 2026 frente a la Parcela 82. Derecha: fotografía pública del alojamiento «Tenplata», mostrando el mismo hastial blanco con piedras incrustadas y cubierta de teja.*

### B. Ortofoto aérea de detalle y contexto de parcelas
![Ortofoto de detalle de {ref_main}](img/{img_det.name})
*Fotografía aérea oficial (GRAFCAN, 12,5 cm) centrada en la Parcela 82 (huella en rojo). Al suroeste de la casa principal se observa un volumen rectangular con vehículos aparcados sin contorno catastral.*

### C. Contexto territorial y desfase de marcadores (Parcela 82 frente a Parcela 96)
![Contexto territorial de {ref_main}](img/{img_ctx.name})
*Relación espacial entre la vivienda verificada (Parcela 82, 2002), el marcador general del mapa (Parcela 96, 1989) y la geolocalización aproximada del Registro Turístico.*

### D. Anexo exterior publicado en el anuncio (patio sur)
![Anexo exterior de Tenplata](img/{img_annex.name})
*Fotografía publicada del porche/anexo con cubierta ligera de chapa metálica y cerramiento perimetral rústico dentro del recinto de la finca.*

## 6. Valoración Urbanística Preliminar

Caso emblemático que valida el enfoque inverso desde el mercado turístico hacia el territorio protegido. A diferencia de fincas anteriores a 1994, la vivienda verificada (`38001A01100082`) data de **2002** en **Suelo Rústico de Protección Natural** dentro del Paisaje Protegido del Barranco de Erques, figura con uso general agrario y suma un anexo exterior sin reflejo catastral. Se recomienda priorizar tres comprobaciones administrativas: (1) título habilitante urbanístico y ambiental de la edificación de 2002 y del anexo del patio; (2) coincidencia exacta entre la referencia catastral explotada y la declarada en la inscripción turística `A-38-4-0003832`; y (3) vigencia del Certificado de Eficiencia Energética y condiciones de habitabilidad.

---
*Informe elaborado el 23/12/2026 a partir de cartografía oficial (Catastro y GRAFCAN), Registro General Turístico de Canarias, fotografía aérea e imágenes públicas a pie de calle.*
"""
    md_path.write_text(md_text, encoding="utf-8")

    # Also write concise Spanish pilot summary index for Barranco de Erques
    index_path = OUT_DIR / "Informe_Piloto_Barranco_de_Erques.md"
    index_text = f"""# Piloto de Auditoría Inversa — Paisaje Protegido del Barranco de Erques (`T-30`)

Fecha: `23/12/2026` | Ámbito: **237,7 ha** (Adeje y Guía de Isora, 100 % de la superficie protegida más franja perimetral de 50 m).

## 1. Síntesis del Piloto

El barrido completo sobre las **50 edificaciones catastrales** y los **3 alojamientos inscritos** en el entorno del Barranco de Erques (mediante 19 círculos de búsqueda deduplicados) identificó **5 entidades únicas** tras agrupar anuncios duplicados de portales de reserva:

| Prioridad | Alojamiento | Situación | Distancia ENP | Suelo | Ref. Catastral | Año | Revisión visual | Ficha |
|---:|:---|:---|---:|:---|:---|---:|:---|:---|
| **1** | **Tenplata / Templata** (`A-38-4-0003832`) | Inscrito y anunciado (4 fichas) | 0,0 m | `SRPN` | `38001A01100082` (verificada) / `38001A01100096` | **2002** / 1989 | Obra rústica + anexo no cartografiado; revisar CEE | [Ver informe]({md_filename}) |
| **2** | **Gestión Inmobiliaria Elodiaz S.L.** (`VV-38-4-0095936`) | Solo en registro oficial | 0,0 m | `SRPN` | `002000400CS21E` (2 unidades, 328 m²) | 1981 | Vista lejana (85 m) sobre finca de platanera | Seguimiento |
| **3** | **VV `A-38-4-0009267`** (`C/ La Pedrera Nº 40`) | Solo en registro oficial | 42,6 m (fuera) | `SRPT-1` | `38001A01100444` (Residencial, 274 m²) | 1999 | Vivienda acabada fuera del límite protegido | Sin incidencias prioritarias |
| — | *Los jardines de abamas suites e resort* | Marcador erróneo | 0,0 m | `SRPN` | `38001A01100470` (0 m²) | — | Camino agrícola vacío junto a TF-47 | Descartado |
| — | *Seaview Holiday Home for 4* | Marcador erróneo | 0,0 m | `SRPN-2` | `38019A00900721` (0 m²) | — | Ladera de barranco sin caminos ni obra | Descartado |

## 2. Conclusión Metodológica

El piloto confirma la eficacia del flujo inverso: **ninguno** de los alojamientos reales del Barranco de Erques disponía de piscina ni había generado alertas en el flujo directo anterior, y sin embargo el cotejo desde el mercado turístico localizó una vivienda vacacional de **2002** (pos-Ley 12/1994) declarada como agraria en pleno `SRPN`, a la vez que permitió depurar automáticamente los marcadores turísticos mal geolocalizados sobre parcelas vacías (`0 m²`).
"""
    index_path.write_text(index_text, encoding="utf-8")

    # Render standalone A4 PDF via render_reportajes_pdf helpers
    html_text = pdf_renderer.md_to_html(md_path)
    # Also strip relative link to pilot summary in standalone PDF
    html_text = re.sub(r"\s*\|\s*<a[^>]*>Volver al resumen piloto</a>", "", html_text)
    # Ensure subsection D also wraps nicely in figure-block
    html_text = re.sub(
        r"(<h3>D\..*?</h3>\s*<p><img[^>]+>(?:<br\s*/?>)?\s*.*?</p>)",
        r'<div class="figure-block">\1</div>',
        html_text,
        flags=re.DOTALL,
    )
    scratch = Path(r"C:\Users\tglla\.gemini\antigravity\brain\741fcb3b-4ee5-4184-b92a-4071d79e0136\scratch")
    scratch.mkdir(parents=True, exist_ok=True)
    html_path = scratch / f"{md_path.stem}.html"
    html_path.write_text(html_text, encoding="utf-8")
    pdf_path = PDF_DIR / f"{md_path.stem}.pdf"
    pdf_renderer.render_pdf(html_path, pdf_path)

    # Also render pilot index PDF
    idx_html = pdf_renderer.md_to_html(index_path)
    idx_html_path = scratch / f"{index_path.stem}.html"
    idx_html_path.write_text(idx_html, encoding="utf-8")
    idx_pdf = PDF_DIR / f"{index_path.stem}.pdf"
    pdf_renderer.render_pdf(idx_html_path, idx_pdf)

    print(f"OK Markdown: {md_path}")
    print(f"OK PDF:      {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    print(f"OK Index:    {idx_pdf} ({idx_pdf.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
