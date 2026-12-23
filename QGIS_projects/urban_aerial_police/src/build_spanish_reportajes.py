"""Build 4 polished Spanish editorial reports (zero technical jargon) in coastal_corridor/enp_44_reportajes/.

Focus references:
  1. 38001A00400128 - Barranco del Infierno (Adeje)
  2. 38001A00400123 - Barranco del Infierno (Adeje)
  3. 38001A01100074 - Barranco de Erques (Adeje)
  4. 38006A00200016 - Montana de Guaza (Arona)

Visuals per case:
  - Ortofoto aerea de detalle (GRAFCAN 12,5 cm)
  - Ortofoto de contexto territorial (260 m)
  - Vista tridimensional (user's Google Earth 3D photo for 38001A00400128; clean Spanish 3D terrain+wireframe for the other 3)
  - Vista a pie de calle (auto-fetch via Street View Static if active on Cloud project; otherwise verified direct Street View link)
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import sys
from typing import Dict, List, Optional, Tuple
import urllib.parse
import urllib.request

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import rasterio
from rasterio.windows import from_bounds

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_enp44_dossiers import (  # noqa: E402
    MASTER_VRT,
    _iter_polygons,
    draw_compass_rose,
    get_font,
    load_enp_building_parts,
    render_3d_card,
)
from gmp_probe_refcat import SOLUTION_HEADER, _get_maps_key, _haversine_m, _http_json, _scrub_secret  # noqa: E402


USER_GE3D_PHOTO_128 = Path(
    r"C:\Users\tglla\.gemini\antigravity\brain\40b9900b-f42d-4c54-b6ac-7d9436fe0ad6\.user_uploaded\media_1797918203015_dd667393.jpg"
)

CASES = [
    {
        "ref": "38001A00400128",
        "filename": "01_38001A00400128_Barranco_del_Infierno.md",
        "title": "Hacienda con piscina y alquiler turistico en Barranco del Infierno",
        "short_enp": "Barranco del Infierno",
        "street_view_url": "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=28.098764,-16.723936",
        "street_view_note": "Acceso por camino rural Diseminado Lomo Cardon 1. La parcela queda ligeramente apartada de la via publica.",
        "ge3d_url": "https://earth.google.com/web/@28.09873687,-16.72390053,154.69126053a,309.05354015d,35y,0h,45.00056634t,0r/data=CgRCAggBOgMKATBCAggA",
        "editorial_summary": (
            "Conjunto de estilo tradicional canario (hacienda) edificado en 1988 dentro de la Reserva Natural Especial "
            "del Barranco del Infierno. Aunque la cartografia catastral europea figura rotulada como uso agrario, "
            "el desglose fiscal interno recoge 636 m2 de vivienda unifamiliar, 40 m2 de aparcamiento y una piscina "
            "de 124 m2 (126 m2 medidos sobre fotografia aerea), sin ninguna unidad declarada de uso agricola. "
            "No consta ninguna vivienda vacacional inscrita en el registro oficial del Gobierno de Canarias a menos de 150 m, "
            "pero Google Maps muestra un anuncio activo de alquiler turistico ('Vrbo Property') en el entorno inmediato (100 m)."
        ),
        "conclusion": (
            "La edificacion principal es anterior tanto a la Ley de Espacios Naturales de Canarias de 1994 como a la Ley "
            "del Suelo de 2017. El interes de inspeccion se centra en dos extremos: (1) la discrepancia entre el uso agrario "
            "publicado y la realidad residencial de gran porte, y (2) la posible explotacion turistica sin registro en una "
            "Reserva Natural Especial."
        ),
    },
    {
        "ref": "38001A00400123",
        "filename": "02_38001A00400123_Barranco_del_Infierno.md",
        "title": "Villa con muro perimetral y piscina en Barranco del Infierno",
        "short_enp": "Barranco del Infierno",
        "street_view_url": "https://maps.app.goo.gl/7YhX95kyiJH2DwnT6",
        "sv_fetch_params": {"lat": 28.096357, "lon": -16.724526, "heading": 44.26, "pitch": 9.87},
        "street_view_note": (
            "La vista a pie de calle evidencia un cerramiento perimetral elevado y opaco que impide observar el interior "
            "de la finca desde el camino publico, contrastando con la magnitud de la piscina y los jardines visibles desde el aire."
        ),
        "cam_azimuth_deg": 224.0,
        "ge3d_url": "https://earth.google.com/web/@28.096660,-16.724309,150a,280d,35y,0h,45t,0r",
        "editorial_summary": (
            "Edificacion de varias alturas levantada en 1987 en el borde interior de la Reserva Natural Especial del Barranco "
            "del Infierno. Pese a aparecer clasificada como uso agrario en la capa general de Catastro, sus unidades reales "
            "suman 344 m2 de vivienda unifamiliar y 67 m2 de zona deportiva/piscina (46,5 m2 de lamina de agua azul detectada "
            "sobre ortofoto). A diferencia de la finca vecina, este entorno inmediato si cuenta con cinco alojamientos "
            "inscritos en el Registro General Turistico y un anuncio activo en Google Maps ('The New Villa Diana by Nolan Group')."
        ),
        "conclusion": (
            "Edificacion originaria previa a 1994, pero con clara orientacion residencial y turistica dentro de un espacio "
            "protegido. La combinacion de cerramiento opaco hacia la calle, piscina de grandes dimensiones y comercializacion "
            "vacacional justifica cotejar si el titulo habilitante original ampara el uso turistico y los volumenes actuales."
        ),
    },
    {
        "ref": "38001A01100074",
        "filename": "03_38001A01100074_Barranco_de_Erques.md",
        "title": "Finca residencial con piscina declarada como agraria en Barranco de Erques",
        "short_enp": "Barranco de Erques",
        "street_view_url": "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=28.160404,-16.781586",
        "street_view_note": "Parcela rodeada de invernaderos de platanera y vegetacion arborea densa junto a Vial Camino 1B.",
        "cam_azimuth_deg": 155.0,
        "ge3d_url": "https://earth.google.com/web/@28.160404,-16.781586,150a,280d,35y,0h,45t,0r",
        "editorial_summary": (
            "Conjunto formado por tres edificaciones separadas (dos de cubierta inclinada de teja y una plana blanca) "
            "dispuestas alrededor de una piscina y jardines con palmeras, fechado en 1993 dentro del Paisaje Protegido "
            "del Barranco de Erques. Aunque la ficha general figura como agraria, el desglose catastral reconoce 65 m2 de "
            "vivienda y 31 m2 de superficie deportiva/piscina. No figuran alojamientos turisticos registrados ni anuncios "
            "comerciales en un radio de 200 m. Un pequeno punto sombreado detectado al este del recinto fue descartado en "
            "la revision visual por tratarse de vegetacion y patio."
        ),
        "conclusion": (
            "Caso representativo de vivienda con ocio privado enclavada entre explotaciones agricolas dentro de un espacio "
            "protegido. Al datar de 1993 (justo antes de la Ley 12/1994), procederia verificar en el archivo municipal "
            "si la piscina y la configuracion actual de los tres volumenes estaban ya presentes en 1993 o se ejecutaron despues."
        ),
    },
    {
        "ref": "38006A00200016",
        "filename": "04_38006A00200016_Montana_de_Guaza.md",
        "title": "Ampliacion no registrada junto a vivienda protegida en Montana de Guaza",
        "short_enp": "Montana de Guaza",
        "street_view_url": "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=28.037790,-16.693112",
        "street_view_note": "Ubicada en la meseta alta de Guaza (Palm-Mar), sin cobertura directa de vehiculo callejero en el acceso interior.",
        "cam_azimuth_deg": 205.0,
        "ge3d_url": "https://earth.google.com/web/@28.037790,-16.693112,150a,280d,35y,0h,45t,0r",
        "editorial_summary": (
            "Edificacion registrada como residencial en 1990 dentro del Monumento Natural de Montana de Guaza. "
            "Este caso ilustra con especial claridad la diferencia entre el plano oficial y la realidad fisica actual: "
            "junto al pequeno nucleo original reconocido por Catastro se adosa una gran ala lateral de cubierta inclinada "
            "de teja (358 m2) que no figura en la huella catastral. No constan piscinas ni anuncios turisticos en las "
            "inmediaciones."
        ),
        "conclusion": (
            "Ejemplo directo de ampliacion exterior sobre suelo rustico de proteccion natural. Mientras el cuerpo original "
            "data de 1990, la comprobacion de la fecha de ejecucion del ala adosada de 358 m2 mediante fotografia aerea "
            "historica determinaria si corresponde a una obra consolidada o a una ampliacion posterior sin cobertura legal."
        ),
    },
]


def draw_outline_pil(draw: ImageDraw.ImageDraw, geom, w2p, color: Tuple[int, int, int], width: int) -> None:
    for pg in _iter_polygons(geom):
        pts = [w2p(x, y) for x, y in pg.exterior.coords]
        if len(pts) >= 2:
            draw.line(pts, fill=color, width=width, joint="curve")


def draw_scale_and_north(draw: ImageDraw.ImageDraw, img_w: int, img_h: int, span_m: float, bar_m: int = 20) -> None:
    px_per_m = img_w / max(span_m, 1e-6)
    bar_px = max(40, int(round(bar_m * px_per_m)))
    x0, y0 = 20, img_h - 30
    draw.rectangle((x0 - 6, y0 - 20, x0 + bar_px + 12, y0 + 14), fill=(15, 23, 42))
    draw.rectangle((x0, y0, x0 + bar_px, y0 + 6), fill=(255, 255, 255))
    f_sm = get_font(12)
    draw.text((x0, y0 - 16), f"{bar_m} m", fill=(255, 255, 255), font=f_sm)

    # North arrow top-right inside image
    nx, ny = img_w - 30, 56
    draw.ellipse((nx - 18, ny - 18, nx + 18, ny + 18), fill=(15, 23, 42))
    draw.polygon([(nx, ny - 13), (nx - 6, ny + 6), (nx, ny + 2), (nx + 6, ny + 6)], fill=(255, 255, 255))
    draw.text((nx - 4, ny + 2), "N", fill=(255, 255, 255), font=get_font(9))


def render_aerial_card(
    vrt_src: rasterio.DatasetReader,
    cx: float,
    cy: float,
    span_m: float,
    out_path: Path,
    title: str,
    subtitle: str,
    cat_geom,
    pool_geoms: List,
    ext_geoms: List,
    highlight_box: Optional[Tuple[float, float, float, float]] = None,
    bar_m: int = 20,
) -> None:
    out_w, out_h = 1000, 620
    half_x = span_m * 0.5
    half_y = half_x * (out_h / out_w)
    xmin, xmax = cx - half_x, cx + half_x
    ymin, ymax = cy - half_y, cy + half_y
    cb = vrt_src.bounds
    xmin, xmax = max(cb.left, xmin), min(cb.right, xmax)
    ymin, ymax = max(cb.bottom, ymin), min(cb.top, ymax)

    win = from_bounds(xmin, ymin, xmax, ymax, transform=vrt_src.transform).round_offsets().round_lengths()
    rgb = np.transpose(vrt_src.read([1, 2, 3], window=win), (1, 2, 0))
    img = Image.fromarray(rgb, mode="RGB").resize((out_w, out_h), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(img)

    def w2p(x: float, y: float) -> Tuple[float, float]:
        return ((x - xmin) / max(xmax - xmin, 1e-6) * out_w, (ymax - y) / max(ymax - ymin, 1e-6) * out_h)

    if highlight_box is not None:
        hx0, hy0, hx1, hy1 = highlight_box
        draw.rectangle([w2p(hx0, hy1), w2p(hx1, hy0)], outline=(255, 255, 102), width=3)

    if cat_geom is not None:
        draw_outline_pil(draw, cat_geom, w2p, (239, 68, 68), 3)
    for pg in pool_geoms:
        draw_outline_pil(draw, pg, w2p, (6, 182, 212), 3)
    for eg in ext_geoms:
        draw_outline_pil(draw, eg, w2p, (245, 158, 11), 3)

    draw_scale_and_north(draw, out_w, out_h, xmax - xmin, bar_m=bar_m)

    # Legend box bottom-right
    leg_lines = [("Rojo: Huella en Catastro", (248, 113, 113))]
    if pool_geoms:
        leg_lines.append(("Cian: Piscina detectada", (34, 211, 238)))
    if ext_geoms:
        leg_lines.append(("Ambar: Ampliacion no registrada", (251, 191, 36)))
    if highlight_box is not None:
        leg_lines.append(("Amarillo: Encuadre de detalle", (254, 240, 138)))
    lx0, ly0 = out_w - 255, out_h - (len(leg_lines) * 18 + 16)
    draw.rectangle((lx0, ly0, out_w - 14, out_h - 14), fill=(15, 23, 42))
    f_leg = get_font(12)
    for idx, (txt, col) in enumerate(leg_lines):
        draw.rectangle((lx0 + 10, ly0 + 10 + idx * 18, lx0 + 22, ly0 + 20 + idx * 18), fill=col)
        draw.text((lx0 + 28, ly0 + 8 + idx * 18), txt, fill=(248, 250, 252), font=f_leg)

    # Top Spanish banner
    banner_h = 54
    canvas = Image.new("RGB", (out_w, out_h + banner_h), color=(15, 23, 42))
    canvas.paste(img, (0, banner_h))
    cdraw = ImageDraw.Draw(canvas)
    cdraw.text((16, 8), title, fill=(255, 255, 255), font=get_font(17))
    cdraw.text((16, 31), subtitle, fill=(148, 163, 184), font=get_font(12))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=90)


def fetch_nearby_lodging(
    ref: str,
    lat: float,
    lon: float,
    maps_key: str,
    lodging_cache: Dict[str, Dict],
    cache_path: Path,
    photo_out: Path,
) -> Tuple[List[Dict], bool, str]:
    ent = lodging_cache.get(ref)
    if ent is None and maps_key:
        req_url = "https://places.googleapis.com/v1/places:searchNearby"
        hdrs = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": maps_key,
            "X-Goog-FieldMask": "places.id,places.displayName,places.primaryType,places.websiteUri,places.googleMapsUri,places.photos,places.location",
            "X-Goog-Maps-Solution-ID": SOLUTION_HEADER,
        }
        body = {
            "includedTypes": ["lodging"],
            "maxResultCount": 5,
            "locationRestriction": {"circle": {"center": {"latitude": lat, "longitude": lon}, "radius": 250.0}},
        }
        status, data = _http_json(req_url, method="POST", headers=hdrs, body_obj=body, secret=maps_key)
        if status == 200:
            items = []
            for pl in data.get("places") or []:
                loc = pl.get("location") or {}
                plat, plon = loc.get("latitude"), loc.get("longitude")
                dist_m = round(_haversine_m(lat, lon, plat, plon), 1) if (plat is not None and plon is not None) else 999.0
                photos = pl.get("photos") or []
                items.append(
                    {
                        "name": (pl.get("displayName") or {}).get("text", ""),
                        "primary_type": pl.get("primaryType", ""),
                        "dist_m": dist_m,
                        "website_uri": pl.get("websiteUri") or "",
                        "google_maps_uri": pl.get("googleMapsUri") or "",
                        "photo_name": photos[0].get("name", "") if photos else "",
                    }
                )
            items.sort(key=lambda x: x["dist_m"])
            ent = {"http_status": 200, "items": items}
        else:
            ent = {"http_status": status, "items": [], "error": _scrub_secret(str(data)[:250], maps_key)}
        lodging_cache[ref] = ent
        cache_path.write_text(_scrub_secret(json.dumps(lodging_cache, ensure_ascii=False, indent=2), maps_key), encoding="utf-8")
    elif ent is None:
        return [], False, "sin_clave"

    items = ent.get("items") or []
    photo_ok = False
    photo_note = "Los portales de alquiler no aportaron fotografia publica a traves del mapa."
    if maps_key:
        for it in items:
            pname = it.get("photo_name") or ""
            if pname:
                media_u = f"https://places.googleapis.com/v1/{pname}/media?maxWidthPx=900"
                try:
                    req = urllib.request.Request(media_u, headers={"X-Goog-Api-Key": maps_key, "X-Goog-Maps-Solution-ID": SOLUTION_HEADER})
                    raw = urllib.request.urlopen(req, timeout=20).read()
                    photo_out.write_bytes(raw)
                    photo_ok = True
                    photo_note = f"Fotografia del anuncio '{it['name']}' ({it['dist_m']} m)."
                    break
                except Exception as exc:
                    photo_note = _scrub_secret(str(exc), maps_key)
    return items, photo_ok, photo_note


def try_fetch_streetview(
    lat: float,
    lon: float,
    heading: Optional[float],
    pitch: Optional[float],
    maps_key: str,
    out_jpg: Path,
) -> Tuple[bool, str]:
    if not maps_key:
        return False, "sin_clave"
    meta_u = f"https://maps.googleapis.com/maps/api/streetview/metadata?location={lat:.6f},{lon:.6f}&radius=150&key={urllib.parse.quote(maps_key)}"
    status, data = _http_json(meta_u, headers={"X-Goog-Maps-Solution-ID": "gmp_git_agentskills_v1"}, secret=maps_key)
    if status != 200 or data.get("status") != "OK":
        return False, str(data.get("status") or data.get("error_message") or f"HTTP {status}")
    params = f"size=900x600&location={lat:.6f},{lon:.6f}&key={urllib.parse.quote(maps_key)}"
    if heading is not None:
        params += f"&heading={heading:.2f}"
    if pitch is not None:
        params += f"&pitch={pitch:.2f}"
    img_u = f"https://maps.googleapis.com/maps/api/streetview?{params}"
    try:
        raw = urllib.request.urlopen(urllib.request.Request(img_u, headers={"User-Agent": "UrbanAerialPolice/1.0"}), timeout=20).read()
        out_jpg.write_bytes(raw)
        return True, f"OK ({data.get('date', '')})"
    except Exception as exc:
        return False, _scrub_secret(str(exc), maps_key)


def main() -> int:
    cdir = Path(r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    rep_dir = cdir / "enp_44_reportajes"
    img_dir = rep_dir / "img"
    dem_cache = cdir / "enp_44_dossiers" / "dem_cache"
    rep_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)

    enp_gdf = gpd.read_file(cdir / "SouthTenerife_Coast_ENP44_Audit.gpkg", layer="enp44_audit_enriched")
    enp_32628 = enp_gdf.to_crs("EPSG:32628")
    ap_pools_32628 = gpd.read_file(cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg", layer="agri_nearby_pools").to_crs("EPSG:32628")
    s3_enp_32628 = gpd.read_file(cdir / "SouthTenerife_Coast_Stage3_VLM.gpkg", layer="vlm_gemini_enp_p90").to_crs("EPSG:32628")
    cache = json.loads((cdir / "enp_44_dossiers" / "enp44_enrichment_cache.json").read_text(encoding="utf-8"))

    target_refs = {c["ref"] for c in CASES}
    refs_by_muni: Dict[str, set] = {}
    for _, r in enp_gdf[enp_gdf["reference"].isin(target_refs)].iterrows():
        refs_by_muni.setdefault(str(r["codmun"]), set()).add(str(r["reference"]))
    parts_map = load_enp_building_parts(refs_by_muni)

    maps_key = _get_maps_key()
    lodging_cache_path = rep_dir / "lodging_cache.json"
    lodging_cache: Dict[str, Dict] = json.loads(lodging_cache_path.read_text(encoding="utf-8")) if lodging_cache_path.exists() else {}
    index_rows = []

    with rasterio.open(str(MASTER_VRT)) as vrt_src:
        for case in CASES:
            ref = case["ref"]
            idx = int(enp_gdf.index[enp_gdf["reference"] == ref][0])
            row = enp_gdf.iloc[idx]
            geom_32628 = enp_32628.geometry.iloc[idx]
            cent = geom_32628.centroid
            lat, lon = float(row["lat"]), float(row["lon"])
            yr = int(row["construction_year"]) if pd.notna(row["construction_year"]) else None
            yr_txt = str(yr) if yr else "Sin dato"
            muni = str(row["municipio"])
            enp_name = str(row["enp_name"])
            enp_cat = str(row["enp_cat"])
            zone = str(row["zone"])

            ent = cache.get(ref, {})
            ovc = ent.get("ovc") or {}
            lcons = ovc.get("lcons") or []
            places = (ent.get("places") or {}).get("items") or []

            # Nearby pools and unmapped extensions
            p_sub = ap_pools_32628[ap_pools_32628.geometry.intersects(geom_32628.buffer(40.0))]
            pool_geoms = [pg for g in p_sub.geometry for pg in _iter_polygons(g)]
            e_sub = s3_enp_32628[s3_enp_32628["parcel_rc"].astype(str) == ref]
            # Keep real building/extension polygons in the Spanish editorial visuals (skip discarded vegetation spot on 074)
            ext_geoms = []
            for _, er in e_sub.iterrows():
                if str(er.get("vlm_class") or "") == "no_edificacion_fp":
                    continue
                ext_geoms.extend(_iter_polygons(er.geometry))

            # 1. Ortofoto aerea de detalle (115 m span)
            det_span = 115.0
            det_path = img_dir / f"{ref}_aerea_detalle.jpg"
            render_aerial_card(
                vrt_src,
                cent.x,
                cent.y,
                det_span,
                det_path,
                f"{ref}  |  {enp_name} ({muni})  |  Año {yr_txt}",
                "Ortofoto aerea de detalle (GRAFCAN, 12,5 cm) con superposicion de Catastro y elementos detectados",
                geom_32628,
                pool_geoms,
                ext_geoms,
                bar_m=20,
            )

            # 2. Ortofoto de contexto territorial (280 m span)
            half_dx = det_span * 0.5
            half_dy = half_dx * (620.0 / 1000.0)
            ctx_path = img_dir / f"{ref}_contexto.jpg"
            render_aerial_card(
                vrt_src,
                cent.x,
                cent.y,
                280.0,
                ctx_path,
                f"{ref}  |  Entorno territorial ({enp_name})",
                "Contexto de caminos de acceso, parcelas colindantes y relieve en el entorno inmediato",
                geom_32628,
                pool_geoms,
                ext_geoms,
                highlight_box=(cent.x - half_dx, cent.y - half_dy, cent.x + half_dx, cent.y + half_dy),
                bar_m=50,
            )

            # 3. Vista tridimensional (upright telephoto + entrance camera + oriented compass rose)
            v3d_path = img_dir / f"{ref}_vista_3d.jpg"
            if ref == "38001A00400128" and USER_GE3D_PHOTO_128.exists():
                im_ge = Image.open(USER_GE3D_PHOTO_128).convert("RGB")
                dr_ge = ImageDraw.Draw(im_ge)
                draw_compass_rose(dr_ge, im_ge.width - 54, 54, 28, 0.0)
                im_ge.save(v3d_path, format="JPEG", quality=92)
                v3d_caption = "Vista fotogrametrica tridimensional de Google Earth orientada al norte (captura aportada)."
            else:
                parts = parts_map.get(ref) or [(pg, 1) for pg in _iter_polygons(geom_32628)]
                az = float(case.get("cam_azimuth_deg", 180.0))
                render_3d_card(
                    vrt_src,
                    cent.x,
                    cent.y,
                    parts,
                    pool_geoms,
                    ext_geoms,
                    dem_cache,
                    v3d_path,
                    f"{ref}  |  {enp_name} ({muni})  |  Año {yr_txt}",
                    "Vista frontal desde el acceso (escala real 1:1, brujula orientada) — consulte Google Earth para malla 3D",
                    half_m=115.0,
                    cam_azimuth_deg=az,
                    cam_dist_m=255.0,
                    cam_elev_deg=36.0,
                    view_angle=20.0,
                    legend_lines=("Rojo: Catastro 3D   Cian: Piscina", "Ambar: Ampliacion   Escala 1:1"),
                )
                v3d_caption = "Modelo topografico con volumetria catastral visto desde el acceso principal (escala real 1:1)."

            # 3b. Nearby rental offerings + booking links + photo if provided
            aloj_path = img_dir / f"{ref}_alojamiento.jpg"
            lodging_items, aloj_ok, aloj_note = fetch_nearby_lodging(
                ref, lat, lon, maps_key, lodging_cache, lodging_cache_path, aloj_path
            )

            # 4. Street View ground-level check (no retries)
            sv_path = img_dir / f"{ref}_pie_de_calle.jpg"
            svp = case.get("sv_fetch_params") or {}
            sv_ok, sv_msg = try_fetch_streetview(
                svp.get("lat", lat),
                svp.get("lon", lon),
                svp.get("heading"),
                svp.get("pitch"),
                maps_key,
                sv_path,
            )
            print(f"  {ref}: 3D=OK | Aerial=OK | Context=OK | StreetView={sv_ok} ({sv_msg})")

            gmaps_u = f"https://maps.google.com/?q={lat:.6f},{lon:.6f}&t=k&z=19"
            idecan_u = str(row["idecan_url"])
            cat_u = f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={urllib.parse.quote(ref)}"

            # Build Spanish report (zero technical jargon!)
            uso_es = {
                "2_agriculture": "Agrario",
                "1_residential": "Residencial",
                "3_industrial": "Industrial",
            }.get(str(row["inspire_use"]), str(row["inspire_use"] or "Sin especificar"))

            md = [
                f"# Informe Territorial — `{ref}`",
                f"## {case['title']}",
                "",
                f"[Abrir en Google Earth 3D]({case['ge3d_url']}) | [Ver a pie de calle (Street View)]({case['street_view_url']}) | [Abrir en IDECanarias]({idecan_u}) | [Ficha de Catastro]({cat_u}) | [Volver al indice](Informe_4_Casos_EENNPP.md)",
                "",
                "---",
                "",
                "## 1. Ficha Territorial y Juridica",
                "",
                "| Campo | Dato registrado |",
                "| :--- | :--- |",
                f"| **Referencia catastral** | `{ref}` |",
                f"| **Espacio Natural Protegido** | {enp_name} ({enp_cat}) |",
                f"| **Municipio** | {muni} |",
                f"| **Clasificacion del suelo** | Suelo Rustico de Proteccion Natural (`{zone}`) |",
                f"| **Direccion** | {ovc.get('address') or '-'} |",
                f"| **Año de construccion** | **{yr_txt}** |",
                f"| **Superficie de parcela** | {ovc.get('parcel_area_m2') or '-'} m2 |",
                f"| **Superficie construida oficial** | {ovc.get('built_total_m2') or int(row['footprint_m2'])} m2 |",
                "",
                "## 2. Resumen Ejecutivo",
                "",
                case["editorial_summary"],
                "",
                "## 3. Contraste Catastral: Uso Declarado frente a Unidades Reales",
                "",
                f"- **Uso general publicado:** `{uso_es}` | **Uso fiscal dominante:** `{ovc.get('use') or '-'}`",
                f"- **Superficie de vivienda identificada en el desglose:** **{float(row['ovc_viv_m2']):.0f} m2**",
                f"- **Piscina / deportivo en el desglose:** **{float(row['ovc_pool_m2']):.0f} m2** (lamina de agua medida sobre foto aerea: **{float(row['hsv_pool_m2']):.1f} m2**)",
                "",
                "| Uso de la unidad | Planta | Puerta | Superficie (m2) | Tipologia |",
                "| :--- | :--- | :--- | ---: | :--- |",
            ]
            for u in lcons:
                md.append(f"| {u['lcd']} | {u['floor']} | {u['door']} | {u['area_m2']} | {u['typology']} |")
            if not lcons:
                md.append("| Sin desglose disponible | - | - | - | - |")

            md.extend([
                "",
                "## 4. Actividad Turistica y Alojamiento",
                "",
                f"- **Viviendas vacacionales inscritas en el Registro General Turistico de Canarias (radio 150 m):** **{int(row['vv_count_150m'])}**",
                f"- **Anuncios de alojamiento detectados en Google Maps (radio 250 m):** **{len(lodging_items)}**",
            ])
            if lodging_items:
                md.append("")
                md.append("| Anuncio de alojamiento | Distancia (m) | Proximidad | Enlace de reserva | Ficha en mapa |")
                md.append("| :--- | ---: | :--- | :--- | :--- |")
                for li in lodging_items:
                    prox = "Parcela inmediata" if li["dist_m"] <= 40.0 else "Entorno cercano (verificar parcela)"
                    book = f"[Abrir anuncio]({li['website_uri']})" if li.get("website_uri") else "Sin enlace directo"
                    gmap = f"[Ver en mapa]({li['google_maps_uri']})" if li.get("google_maps_uri") else "-"
                    md.append(f"| {li['name']} | {li['dist_m']} | {prox} | {book} | {gmap} |")
                md.append("")
                if aloj_ok:
                    md.append(f"![Fotografia del alojamiento proximo a {ref}](img/{ref}_alojamiento.jpg)")
                    md.append(f"*{aloj_note}*")
                else:
                    md.append(f"*{aloj_note}*")
            elif places:
                md.append("")
                md.append("| Nombre publico | Tipo | Estado | Distancia (m) |")
                md.append("| :--- | :--- | :--- | ---: |")
                for pl in places[:6]:
                    md.append(f"| {pl['name']} | {pl['primary_type']} | {pl['status']} | {pl['dist_m']} |")

            md.extend([
                "",
                "## 5. Galeria Fotografica Multiescala",
                "",
                "### A. Vista tridimensional",
                f"![Vista 3D de {ref}](img/{ref}_vista_3d.jpg)",
                f"*{v3d_caption}* [Abrir vista fotogrametrica interactiva en Google Earth]({case['ge3d_url']}).",
                "",
                "### B. Ortofoto aerea de detalle",
                f"![Ortofoto de detalle de {ref}](img/{ref}_aerea_detalle.jpg)",
                "*Fotografia aerea oficial (GRAFCAN, 12,5 cm) con superposicion de la huella catastral y elementos detectados.*",
                "",
                "### C. Contexto territorial",
                f"![Contexto territorial de {ref}](img/{ref}_contexto.jpg)",
                "*Encuadre amplio de accesos, parcelas vecinas y relieve circundante.* [Abrir mapa de Google]({0}).".format(gmaps_u),
                "",
                "### D. Vista a pie de calle",
            ])
            if sv_ok:
                md.append(f"![Vista a pie de calle de {ref}](img/{ref}_pie_de_calle.jpg)")
                md.append(f"*Fotografia tomada desde la via publica ({sv_msg}).* {case['street_view_note']} [Abrir en Street View]({case['street_view_url']}).")
            else:
                md.append(f"{case['street_view_note']}")
                md.append(f"- [Abrir fotografia panoramica a pie de calle (Google Street View)]({case['street_view_url']})")

            md.extend([
                "",
                "## 6. Valoracion Urbanistica Preliminar",
                "",
                case["conclusion"],
                "",
                "---",
                f"*Informe elaborado el {datetime.now(timezone.utc).strftime('%d/%m/%Y')} a partir de cartografia oficial (Catastro y GRAFCAN), Registro General Turistico de Canarias e imagenes aereas.*",
            ])

            doc_p = rep_dir / case["filename"]
            doc_p.write_text("\n".join(md) + "\n", encoding="utf-8")
            index_rows.append(
                {
                    "ref": ref,
                    "filename": case["filename"],
                    "enp": enp_name,
                    "muni": muni,
                    "yr": yr_txt,
                    "uso": uso_es,
                    "viv": f"{float(row['ovc_viv_m2']):.0f} m2",
                    "pool": f"{float(row['hsv_pool_m2']):.1f} m2",
                    "vv": int(row["vv_count_150m"]),
                    "lodg": str(row["places_nearest_lodging"] or "-"),
                }
            )

    # Index report in Spanish
    idx_md = [
        "# Informe de Cuatro Casos Singulares en Espacios Naturales Protegidos",
        "",
        f"Fecha: `{datetime.now(timezone.utc).strftime('%d/%m/%Y')}` | Ambito: Tenerife (Adeje y Arona).",
        "",
        "Seleccion de cuatro edificaciones representativas situadas en el interior de Espacios Naturales Protegidos, "
        "contrastando su año de construccion, el uso oficial registrado en Catastro, la presencia de piscinas o ampliaciones "
        "y los indicios de actividad turistica.",
        "",
        "| Referencia | Espacio Natural | Municipio | Año | Uso declarado | Vivienda real | Piscina | Viv. Vac. | Anuncio en mapa |",
        "| :--- | :--- | :--- | ---: | :--- | ---: | ---: | ---: | :--- |",
    ]
    for r in index_rows:
        idx_md.append(
            f"| [`{r['ref']}`]({r['filename']}) | {r['enp']} | {r['muni']} | {r['yr']} | "
            f"{r['uso']} | **{r['viv']}** | {r['pool']} | {r['vv']} | {r['lodg']} |"
        )
    idx_md.extend([
        "",
        "## Nota sobre la antiguedad",
        "Las cuatro edificaciones originales constan con fecha de construccion anterior a la Ley de Espacios Naturales "
        "de Canarias de 1994 (entre 1987 y 1993). El analisis distingue, por tanto, entre el casco historico original "
        "y los elementos potencialmente posteriores o incompatibles: ampliaciones fuera de la huella registrada, piscinas "
        "no concordantes con el uso agrario y explotacion turistica en suelo rustico protegido.",
    ])
    (rep_dir / "Informe_4_Casos_EENNPP.md").write_text("\n".join(idx_md) + "\n", encoding="utf-8")
    print(f"Saved 4 Spanish reports + index in {rep_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
