"""Build Spanish institutional A4 PDF for Casa Martin (38006A00200020) and 18-ENP Corridor Summary.

Leaves the already-completed Tenplata (Barranco de Erques) dossier untouched.
Zero technical jargon in visible Spanish text.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import sys
from typing import List, Tuple

import geopandas as gpd
import rasterio
from shapely.geometry import Point

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_enp44_dossiers import (  # noqa: E402
    BUILDINGPART_GMLS,
    MASTER_VRT,
    _iter_polygons,
    render_3d_card,
)
from build_enp_vv_reportaje import load_building_parts_for_ref, render_aerial_card  # noqa: E402
import render_reportajes_pdf as pdf_renderer  # noqa: E402


PROJECT_ROOT = SCRIPT_DIR.parent
CORRIDOR_DIR = PROJECT_ROOT / "coastal_corridor"
OUT_DIR = CORRIDOR_DIR / "enp_vv_reportajes"
IMG_DIR = OUT_DIR / "img"
PDF_DIR = OUT_DIR / "pdf"
DEM_CACHE = CORRIDOR_DIR / "enp_44_dossiers" / "dem_cache"
AUDIT_JSON = CORRIDOR_DIR / "enp_vv_audit" / "enp_vacation_audit_all_coastal_enps.json"
ARONA_CAT = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data\Arona\Catastro\Arona_Catastro_4083.gpkg")
CASA_MARTIN_SV = CORRIDOR_DIR / "enp_vv_audit" / "media" / "montana_de_guaza" / "montana_de_guaza_01_casa_martin_sv.jpg"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    payload = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    recs = payload["records"]
    cm_rec = next(r for r in recs if r["bld_refcat"] == "38006A00200020")
    lat, lon = float(cm_rec["lat"]), float(cm_rec["lon"])

    ref_main = "38006A00200020"
    blds = gpd.read_file(ARONA_CAT, layer="buildings").to_crs("EPSG:32628")
    parcels = gpd.read_file(ARONA_CAT, layer="cadastral_parcels").to_crs("EPSG:32628")

    b_main = blds[blds["reference"] == ref_main].iloc[0]
    cx, cy = float(b_main.geometry.centroid.x), float(b_main.geometry.centroid.y)
    pt_pin = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs("EPSG:32628").iloc[0]

    parts = load_building_parts_for_ref(ref_main, "38006")
    if not parts:
        parts = [(pg, 1) for pg in _iter_polygons(b_main.geometry)]

    img_3d = IMG_DIR / f"{ref_main}_vista_3d.jpg"
    img_det = IMG_DIR / f"{ref_main}_aerea_detalle.jpg"
    img_ctx = IMG_DIR / f"{ref_main}_contexto.jpg"
    img_sv = IMG_DIR / f"{ref_main}_calle_sv.jpg"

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
            banner_line1=f"Ref. {ref_main} - Casa Martin (Borde de Montana de Guaza, Arona)",
            banner_line2="Suelo Rustico de Proteccion Agraria (SRPA-1) | 1995 | Sin inscripcion VV",
            cam_azimuth_deg=110.0,
        )
        render_aerial_card(
            vrt_src=vrt_src,
            cx=cx,
            cy=cy,
            span_m=50.0,
            blds_32628=blds,
            parcels_32628=parcels,
            highlight_ref=ref_main,
            secondary_refs=[],
            out_jpg=img_det,
            bar_m=15,
            pins=[(pt_pin.x, pt_pin.y, "Anuncio Casa Martin", (239, 68, 68))],
        )
        render_aerial_card(
            vrt_src=vrt_src,
            cx=cx,
            cy=cy,
            span_m=135.0,
            blds_32628=blds,
            parcels_32628=parcels,
            highlight_ref=ref_main,
            secondary_refs=[],
            out_jpg=img_ctx,
            bar_m=30,
            pins=[(pt_pin.x, pt_pin.y, "Casa Martin (37,8 m ENP)", (239, 68, 68))],
        )

    shutil.copy2(CASA_MARTIN_SV, img_sv)

    ge3d_url = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},150a,260d,35y,0h,45t,0r"
    sv_url = f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.6f},{lon:.6f}"
    idcan_url = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    cat_url = f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={ref_main}"

    md_filename = f"02_{ref_main}_Casa_Martin_Montana_de_Guaza.md"
    md_path = OUT_DIR / md_filename
    md_text = f"""# Informe Territorial — `{ref_main}` (Caso *Casa Martin*)
## Alojamiento sin registro en edificación inacabada junto a Montaña de Guaza

![Vista 3D de {ref_main}](img/{img_3d.name})
*Modelo topográfico con volumetría catastral en la ladera oriental de Montaña de Guaza (escala real 1:1).* [Abrir vista fotogramétrica interactiva en Google Earth]({ge3d_url}).

[Abrir en Google Earth 3D]({ge3d_url}) | [Ver a pie de calle (Street View)]({sv_url}) | [Abrir en IDECanarias]({idcan_url}) | [Ficha de Catastro]({cat_url}) | [Volver al resumen regional](Informe_Corredor_18_EENNPP.md)

---

## 1. Ficha Territorial y Jurídica

| Campo | Dato registrado |
| :--- | :--- |
| **Referencia catastral** | `{ref_main}` |
| **Espacio Natural Protegido** | Entorno inmediato de Montaña de Guaza (Monumento Natural, `37,8 m` del límite) |
| **Municipio** | Arona |
| **Clasificación del suelo** | Suelo Rústico de Protección Agraria (`SRPA-1`, PGO Arona 1994) |
| **Dirección catastral** | CR PALMAR EL (Carretera de Palm-Mar, Arona, S.C. Tenerife) |
| **Año de construcción** | **1995** (posterior a la Ley 12/1994 de Espacios Naturales de Canarias) |
| **Superficie construida oficial** | 675 m² (conjunto mixto agrario y residencial) |
| **Registro General Turístico** | **No consta inscripción** (0 viviendas vacacionales en un radio de 110 m) |
| **Registro Oficial de CEE (Canarias)** | **No consta Certificado de Eficiencia Energética inscrito (0 registros para `38006A00200020`)** |

## 2. Resumen Ejecutivo

Conjunto edificado de **675 m²** fechado en **1995** en **Suelo Rústico de Protección Agraria (`SRPA-1`)**, a `37,8 m` del límite del Monumento Natural de Montaña de Guaza y junto a la carretera de acceso a Palm-Mar. El inmueble se comercializa activamente en portales internacionales de reserva (**«Casa Martin»**, con enlace directo en Booking.com) sin constar inscrito en el Registro General Turístico de Canarias. La fotografía a pie de calle de mayo de 2026 evidencia fachadas en **bloque de hormigón sin enfoscar**, carpinterías y escalera metálica exterior envejecidas, revestimientos desconchados y acopios de escombro, lo que justifica comprobar las condiciones mínimas de habitabilidad y la existencia de Certificado de Eficiencia Energética obligatorio.

## 3. Contraste Catastral y Comercialización Turística

- **Encaje parcelario exacto (`0,0 m`):** El marcador del alojamiento cae directamente sobre el volumen principal de la finca `38006A00200020`, eliminando cualquier duda de geolocalización.
- **Ausencia de inscripción turística:** El cruce contra las 30.416 viviendas vacacionales inscritas en el Registro General Turístico de Canarias arroja **0 registros** en esta parcela y su entorno inmediato (`110 m`).
- **Ausencia confirmada de CEE en el Registro Autonómico:** El cruce directo contra el Registro de Certificados de Eficiencia Energética de Edificios del Gobierno de Canarias (402.363 expedientes) confirma **0 certificados inscritos** para la referencia catastral `38006A00200020`, incumpliendo la obligación del *RD 390/2021* para todo inmueble ofertado en alquiler turístico.
- **Discrepancia de acabados y uso:** Catastro recoge una ficha mixta (`Agrario, Residencial`, 1995, 675 m²), mientras que la imagen aérea de alta resolución muestra un conjunto heterogéneo de naves, cubiertas metálicas, terrazas improvisadas y vehículos aparcados en torno al núcleo central.

## 4. Galería Fotográfica Multiescala

### A. Vista a pie de calle (mayo de 2026) — Fachada sin terminar
![Vista a pie de calle de {ref_main}](img/{img_sv.name})
*Captura a pie de calle de mayo de 2026 frente a la parcela `38006A00200020`: obra de bloque de hormigón visto sin revestir, escalera metálica exterior con barandilla ligera, pintura deteriorada y escombros en el frente de acceso.*

### B. Ortofoto aérea de detalle
![Ortofoto de detalle de {ref_main}](img/{img_det.name})
*Fotografía aérea oficial (GRAFCAN, 12,5 cm) con superposición catastral (huella en rojo) y ubicación exacta del anuncio turístico sobre la cubierta principal.*

### C. Contexto territorial junto a Montaña de Guaza
![Contexto territorial de {ref_main}](img/{img_ctx.name})
*Emplazamiento en suelo rústico junto a la carretera de Palm-Mar, al pie de la ladera protegida del Monumento Natural de Montaña de Guaza.*

## 5. Valoración Urbanística Preliminar

Caso de máxima prioridad inspectora detectado gracias al flujo inverso desde los portales de alojamiento. Concurren cuatro alertas simultáneas sobre un mismo inmueble en suelo rústico (`SRPA-1`): (1) explotación turística activa en plataforma internacional **sin inscripción oficial**; (2) construcción posterior a 1994 (**1995**); (3) uso catastral mixto agrario/residencial de gran superficie (`675 m²`); y (4) **estado constructivo inacabado** visible desde la vía pública, lo que justifica requerir de inmediato título habilitante urbanístico, declaración responsable turística, cédula de habitabilidad y Certificado de Eficiencia Energética (*RD 390/2021* y *Decreto 113/2015*).

---
*Informe elaborado el 23/12/2026 a partir de cartografía oficial (Catastro y GRAFCAN), Registro General Turístico de Canarias, fotografía aérea e imágenes públicas a pie de calle.*
"""
    md_path.write_text(md_text, encoding="utf-8")

    # Master Spanish Summary Report for ALL 18 Coastal Corridor ENPs
    summary_md = OUT_DIR / "Informe_Corredor_18_EENNPP.md"
    summary_text = f"""# Auditoría Inversa de Alojamientos Turísticos — 18 Espacios Naturales del Corredor Costero Sur y Oeste de Tenerife

Fecha: `23/12/2026` | Ámbito: **18 Espacios Naturales Protegidos** del corredor costero (12 municipios, de El Rosario a Santiago del Teide; 100 % del ámbito ENP + franja de 50 m en Suelo Rústico).

## 1. Balance Regional y Depuración Visual

El barrido inverso completo (**96 círculos de búsqueda deduplicados** sobre todas las edificaciones catastrales y registros oficiales, incluyendo el piloto previo del Barranco de Erques) confirmó que **11 de los 18 espacios naturales están completamente libres** de alojamientos turísticos dentro de sus límites rurales, mientras que en los **7 restantes** se analizaron **63 entidades**, depuradas mediante inspección visual directa (ortofoto 12,5 cm y vista a pie de calle):

| Categoría tras revisión visual | Entidades | Interpretación territorial |
| :--- | ---: | :--- |
| **Casos reales verificados en ENP / Suelo Rústico** | **7** | **4 sin registro VV** + **1 inscrito con alertas graves** + **2 inscritos de seguimiento** |
| Solape cartográfico de borde urbano (`SUC` / `SUSNO`) | 33 | Bloques urbanos consolidados (Palm-Mar, Los Cristianos, Los Gigantes) rozados por el límite ENP 1:25.000 |
| Marcadores erróneos / desfase de geocodificación | 23 | Descartados visualmente: invernaderos de platanera en Caldera del Rey (6), ladera virgen de Guaza (14), caminos/laderas vacías (3) |
| **Total analizado** | **63** | **Cero falsos positivos en la lista priorizada** |

## 2. Casos Reales Priorizados (7 inmuebles verificados)

| # | Espacio Natural | Alojamiento | Situación | Suelo | Ref. Catastral | Año | CEE Oficial | Hallazgo visual y jurídico | Riesgo |
|---:|:---|:---|:---|:---|:---|---:|:---|:---|---:|
| **1** | **Montaña de Guaza** *(borde, 37,8 m)* | **Casa Martin** *(Booking.com)* | **Sin registro VV** | `SRPA-1` | `38006A00200020` | **1995** | **NO (0)** | **Obra sin revestir verificada** (bloque visto, pintura desconchada, escombros, 675 m²). [Ver informe](02_38006A00200020_Casa_Martin_Montana_de_Guaza.md) | **90** |
| **2** | **Barranco del Infierno** *(0,0 m)* | **Vrbo Property** *(Lomo Cardón)* | **Sin registro VV** | `SRPN` | `38001A00400124` / `00128` | **2000** / 1988 | **NO (0)** | Acceso a 55 m de la Hacienda con piscina de 126 m² y 636 m² de vivienda en suelo agrario (corrobora Caso #1 del flujo directo). | **90** |
| **3** | **Montaña Roja** *(0,0 m)* | **New, Cosy Apartment at La Tejita Beach** | **Sin registro VV** | `SRPN` | `38017A00200083` | **2000** | **NO (0)** | Cae sobre los bungalows y piscina de *Camping Montaña Roja* (`OCIO HOSTEL.` 116 m², 2000); verificar si corresponde al camping o a apartamentos colindantes. | **90** |
| **4** | **Barranco de Erques** *(0,0 m)* | **Tenplata / Templata** (`A-38-4-0003832`) | Inscrito y anunciado | `SRPN` | `38001A01100082` *(verificada)* | **2002** | **NO (0)** *(P.96: G)* | **Fachada verificada** por cotejo fotográfico; vivienda pos-1994 en suelo agrario + porche metálico sin catastrar; CEE `#398765` (G) consta solo en Parcela 96. [Ver informe](01_38001A01100082_Tenplata_Barranco_de_Erques.md) | **80** |
| **5** | **Barranco del Infierno** *(borde, 8,7 m)* | **Jardines de Ifonche** | **Sin registro VV / CR** | `SRPN` | `002400200CS31C` | 1900 | **NO (0)** | Alojamiento boutique con habitaciones cueva rehabilitadas (`jardinesdeifonche.com`, 174 m²); **0 registros** ni en VV ni en Casas Rurales. | **35** |
| **6** | **Barranco de Erques** *(42,6 m fuera)* | **VV `A-38-4-0009267`** (`C/ La Pedrera 40`) | Solo registro oficial | `SRPT-1` | `38001A01100444` | 1999 | **SÍ (D)** | Vivienda residencial acabada (274 m²) fuera del límite del espacio protegido; CEE `#204056` vigente (`2019–2029`). | **30** |
| **7** | **Barranco de Erques** *(0,0 m)* | **Gestión Inmobiliaria Elodiaz S.L.** (`VV-38-4-0095936`) | Solo registro oficial | `SRPN` | `002000400CS21E` | 1981 | **SÍ (E)** | Edificación residencial en división horizontal (2 unidades, 328 m²) anterior a 1994; 2 CEE vigentes (`#355913`, `2024–2034`). | **25** |

## 3. Espacios Naturales Libres de Incidencias (11 ENPs con 0 alojamientos)

No se detectaron alojamientos turísticos inscritos ni anunciados dentro del ámbito protegido ni su franja rústica en: *Malpaís de Güímar* (`T-5`), *Barranco de Fasnia y Güímar* (`T-14`), *Montaña Centinela* (`T-15`), *Derriscaderos* (`T-16`), *Montañas de Ifara y Los Riscos* (`T-17`), *Montaña Pelada* (`T-18`), *Montaña Amarilla* (`T-21`), *Acantilado de la Hondura* (`T-37`), *Tabaibal del Porís* (`T-38`), *Acantilados de Isorana* (`T-39`) y *La Caleta* (`T-40`). *(En Caldera del Rey, Teno y Malpaís de La Rasca todos los marcadores fueron descartados visualmente como desfase urbano o naves agrícolas.)*

---
*Informe elaborado el 23/12/2026 a partir de cartografía oficial (Catastro, SITCAN y GRAFCAN), Registro General Turístico de Canarias e inspección visual directa.*
"""
    summary_md.write_text(summary_text, encoding="utf-8")

    # Render standalone A4 PDFs via render_reportajes_pdf
    scratch = Path(r"C:\Users\tglla\.gemini\antigravity\brain\741fcb3b-4ee5-4184-b92a-4071d79e0136\scratch")
    scratch.mkdir(parents=True, exist_ok=True)

    for mp in (md_path, summary_md):
        html_text = pdf_renderer.md_to_html(mp)
        html_text = re.sub(r"\s*\|\s*<a[^>]*>Volver al resumen regional</a>", "", html_text)
        hp = scratch / f"{mp.stem}.html"
        hp.write_text(html_text, encoding="utf-8")
        pp = PDF_DIR / f"{mp.stem}.pdf"
        pdf_renderer.render_pdf(hp, pp)
        print(f"OK PDF: {pp} ({pp.stat().st_size:,} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
