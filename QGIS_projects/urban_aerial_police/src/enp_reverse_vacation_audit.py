"""Reversed ENP Vacation-Home Audit Workflow (VV / Google Maps Lodging -> CLA + Catastro).

Implements the 5-step architecture defined in:
  coastal_corridor/PLAN_REVERSED_ENP_VACATION_HOMES.md

Instead of starting from unmapped buildings or swimming pools and looking up
vacation rentals by loose 150 m proximity, this pipeline starts from:
  1. Official Gobierno de Canarias Viviendas Vacacionales registry (0 API cost)
  2. Google Maps Places API (New) `searchNearby` (`includedTypes: ["lodging"]`)
     over deduplicated 200 m search circles centered strictly on Catastro
     building / VV clusters inside the target ENP (+ buffer).

Then performs exact entity resolution (`registered_and_listed`, `registered_only`,
`shadow_unregistered`), exact point-in-polygon CLA zoning & Catastro parcel/building
attribution (using full municipal Catastro + SIPU CLA datasets, not clipped to the
2.5 km coastal band), Catastro OVC `Consulta_DNPRC` lookup, deterministic compliance
red flags, and exterior photo acquisition (Street View + Places Photos) for visual
CEE / unfinished-facade inspection.

Never prints, logs, or writes GOOGLE_MAPS_API_KEY. Never auto-retries HTTP 400/403/429.

Usage (System Python 3.12):
  C:\\Python312\\python.exe src\\enp_reverse_vacation_audit.py --enp "Barranco de Erques"
  C:\\Python312\\python.exe src\\enp_reverse_vacation_audit.py --all-coastal-enps
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from difflib import SequenceMatcher
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.validation import make_valid

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from coastal_stage0_prepare import COAST_RAW_ROOT, ENP_SHP, GIS_DATA_ROOT, MUNI_SHP, MUNICIPALITIES  # noqa: E402
from gmp_probe_refcat import (  # noqa: E402
    SOLUTION_HEADER,
    USER_AGENT,
    _get_maps_key,
    _haversine_m,
    _http_json,
    _scrub_secret,
    fetch_catastro_ovc,
)


PROJECT_ROOT = SCRIPT_DIR.parent
CORRIDOR_DIR = PROJECT_ROOT / "coastal_corridor"
OUT_ROOT = CORRIDOR_DIR / "enp_vv_audit"
MEDIA_DIR = OUT_ROOT / "media"
VV_GPKG = CORRIDOR_DIR / "Canarias_VV_Tenerife.gpkg"
STAGE0_GPKG = CORRIDOR_DIR / "SouthTenerife_Coast_Stage0_Audit.gpkg"
STAGE2_GPKG = CORRIDOR_DIR / "SouthTenerife_Coast_Stage2_Candidates.gpkg"
AGRIPOOL_GPKG = CORRIDOR_DIR / "SouthTenerife_Coast_AgriPool_Audit.gpkg"
MASTER_GPKG = CORRIDOR_DIR / "SouthTenerife_ENP_Vacation_Audit.gpkg"
RCEE_INDEX_CSV = OUT_ROOT / "open_data" / "rcee_tenerife_index.csv"
_RCEE_CACHE: Optional[Dict[str, List[Dict[str, str]]]] = None


def load_rcee_lookup() -> Dict[str, List[Dict[str, str]]]:
    """Load Tenerife official CEE registry (rcee_tenerife_index.csv) keyed by 14-char REFCAT."""
    global _RCEE_CACHE
    if _RCEE_CACHE is not None:
        return _RCEE_CACHE
    lookup: Dict[str, List[Dict[str, str]]] = {}
    if RCEE_INDEX_CSV.exists():
        df = pd.read_csv(RCEE_INDEX_CSV, dtype=str)
        for _, r in df.iterrows():
            rc = str(r.get("rc14") or "").strip().upper()[:14]
            if len(rc) == 14:
                lookup.setdefault(rc, []).append(
                    {
                        "reg": str(r.get("numero_registro") or ""),
                        "fecha": str(r.get("fecha_registro") or ""),
                        "vence": str(r.get("fecha_vencimiento") or ""),
                        "consumo": str(r.get("calificacion_consumo_anual") or ""),
                        "emision": str(r.get("calificacion_emision_anual") or ""),
                        "ubicacion": str(r.get("ubicacion") or ""),
                    }
                )
    _RCEE_CACHE = lookup
    return lookup


def attach_official_cee(row: Dict[str, Any]) -> Dict[str, Any]:
    """Attach official Gobierno de Canarias CEE registry lookup fields by 14-char REFCAT."""
    rcee = load_rcee_lookup()
    ref14 = str(row.get("bld_refcat") or row.get("parcel_refcat") or "").strip().upper()[:14]
    hits = rcee.get(ref14, []) if len(ref14) == 14 else []
    row["has_official_cee"] = len(hits) > 0
    row["cee_count"] = len(hits)
    if hits:
        latest = hits[-1]
        row["cee_reg_num"] = latest["reg"]
        row["cee_rating"] = f"{latest['consumo']}/{latest['emision']}"
        row["cee_fecha_registro"] = latest["fecha"]
        row["cee_fecha_vencimiento"] = latest["vence"]
        row["cee_ubicacion"] = latest["ubicacion"]
    else:
        row["cee_reg_num"] = ""
        row["cee_rating"] = ""
        row["cee_fecha_registro"] = ""
        row["cee_fecha_vencimiento"] = ""
        row["cee_ubicacion"] = ""
    return row

OGR2OGR = r"C:\OSGeo4W\bin\ogr2ogr.exe"

PLACES_FIELD_MASK = (
    "places.id,places.displayName,places.location,places.websiteUri,"
    "places.googleMapsUri,places.primaryType,places.types,"
    "places.formattedAddress,places.businessStatus,places.photos"
)

GENERIC_LODGING_TOKENS = {
    "holiday", "home", "house", "villa", "casa", "rural", "finca", "apartamento",
    "apartment", "studio", "estudio", "hotel", "hostal", "alojamiento", "vacacional",
    "tenerife", "adeje", "arona", "guia", "isora", "canarias", "canary", "islands",
    "by", "the", "la", "el", "los", "las", "de", "del", "en", "y", "sin", "denominacion",
    "gestion", "inmobiliaria", "sl", "s", "l", "property", "vrbo", "airbnb", "booking",
    "bungalow", "chalet", "cottage", "suite", "suites", "rooms", "room", "retreat",
}


def strip_accents(text: str) -> str:
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def slugify(text: str) -> str:
    s = strip_accents(text).lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s or "enp"


def normalize_name(text: str) -> str:
    s = strip_accents(text).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    tokens = [t for t in s.split() if t and t not in GENERIC_LODGING_TOKENS]
    if not tokens:
        tokens = [t for t in s.split() if t]
    return " ".join(tokens)


def name_similarity(a: str, b: str) -> float:
    na = normalize_name(a)
    nb = normalize_name(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    if na in nb or nb in na:
        return max(0.85, SequenceMatcher(None, na, nb).ratio())
    return SequenceMatcher(None, na, nb).ratio()


def fix_catastro_encoding(text: str) -> str:
    if not text:
        return ""
    # Common Spanish Catastro OVC cp850/latin-1 glitches
    return text.replace("¥", "Ñ").replace("¤", "ñ").strip()


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def load_json_cache(path: Path) -> Dict[str, Any]:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_json_cache(path: Path, data: Dict[str, Any], secret: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(_scrub_secret(text, secret), encoding="utf-8")


def find_municipal_paths(codmun: str, slug: str) -> Tuple[Optional[Path], Optional[Path]]:
    """Locate full municipal Catastro GPKG and SIPU CLA.shp for a municipality."""
    muni_cfg = next((m for m in MUNICIPALITIES if m["codmun"] == codmun), None)
    catastro_path: Optional[Path] = None
    cla_path: Optional[Path] = None

    if muni_cfg and muni_cfg.get("local_catastro"):
        p = Path(muni_cfg["local_catastro"])
        if p.exists():
            catastro_path = p
    if catastro_path is None:
        p = COAST_RAW_ROOT / f"{codmun}_{slug}" / "catastro" / f"{slug}_Catastro_4083.gpkg"
        if p.exists():
            catastro_path = p
        else:
            cand = list((COAST_RAW_ROOT / f"{codmun}_{slug}" / "catastro").glob("*_Catastro_4083.gpkg")) if (COAST_RAW_ROOT / f"{codmun}_{slug}" / "catastro").exists() else []
            if cand:
                catastro_path = cand[0]

    if muni_cfg and muni_cfg.get("local_cla"):
        p = Path(muni_cfg["local_cla"])
        if p.exists():
            cla_path = p
    if cla_path is None:
        sipu_dir = COAST_RAW_ROOT / f"{codmun}_{slug}" / "sipu"
        if sipu_dir.exists():
            cands = sorted(sipu_dir.rglob("CLA.shp"))
            if not cands:
                cands = sorted(sipu_dir.rglob("*CLA*.shp"))
            if cands:
                cla_path = cands[0]

    return catastro_path, cla_path


def load_enp_municipal_context(
    enp_geom,
    buffer_m: float,
) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame, List[str]]:
    """Load full municipal Catastro buildings, parcels, and SIPU CLA covering ENP + buffer."""
    search_clip = enp_geom.buffer(buffer_m + 200.0)
    muni_gdf = gpd.read_file(MUNI_SHP).to_crs("EPSG:4083")
    hit_munis = muni_gdf[muni_gdf.geometry.intersects(search_clip)]

    # Map intersecting municipalities to MUNICIPALITIES entries
    codmun_map = {m["codmun"]: m for m in MUNICIPALITIES}
    name_map = {strip_accents(m["name"]).lower(): m for m in MUNICIPALITIES}

    selected_cfgs: Dict[str, Dict[str, str]] = {}
    for _, r in hit_munis.iterrows():
        for col in ("codmun", "CODMUN", "codigo", "CODIGO", "cod_mun", "ine"):
            if col in r.index and r[col] is not None:
                c = str(r[col]).strip()[:5]
                if c in codmun_map:
                    selected_cfgs[c] = codmun_map[c]
        for col in ("municipio", "MUNICIPIO", "nombre", "NOMBRE", "etiqueta"):
            if col in r.index and r[col] is not None:
                nm = strip_accents(str(r[col])).lower().strip()
                if nm in name_map:
                    cfg = name_map[nm]
                    selected_cfgs[cfg["codmun"]] = cfg

    if not selected_cfgs:
        # Fallback: check every coastal municipality GPKG bbox
        for m in MUNICIPALITIES:
            selected_cfgs[m["codmun"]] = m

    blds_list: List[gpd.GeoDataFrame] = []
    parcels_list: List[gpd.GeoDataFrame] = []
    cla_list: List[gpd.GeoDataFrame] = []
    loaded_names: List[str] = []

    for codmun, cfg in selected_cfgs.items():
        cat_path, cla_path = find_municipal_paths(codmun, cfg["slug"])
        if cat_path and cat_path.exists():
            try:
                b = gpd.read_file(cat_path, layer="buildings", bbox=tuple(search_clip.bounds))
                if b.crs is None:
                    b = b.set_crs("EPSG:4083")
                elif b.crs.to_epsg() != 4083:
                    b = b.to_crs("EPSG:4083")
                b = b[b.geometry.intersects(search_clip)].copy()
                if len(b):
                    b["codmun"] = codmun
                    b["municipio"] = cfg["name"]
                    blds_list.append(b)
            except Exception as exc:
                print(f"  [WARN] Failed reading buildings from {cat_path}: {exc}")

            try:
                p = gpd.read_file(cat_path, layer="cadastral_parcels", bbox=tuple(search_clip.bounds))
                if p.crs is None:
                    p = p.set_crs("EPSG:4083")
                elif p.crs.to_epsg() != 4083:
                    p = p.to_crs("EPSG:4083")
                p = p[p.geometry.intersects(search_clip)].copy()
                if len(p):
                    p["codmun"] = codmun
                    p["municipio"] = cfg["name"]
                    parcels_list.append(p)
            except Exception as exc:
                print(f"  [WARN] Failed reading parcels from {cat_path}: {exc}")

        if cla_path and cla_path.exists():
            try:
                c = gpd.read_file(cla_path, bbox=tuple(search_clip.bounds))
                if c.crs is None:
                    c = c.set_crs("EPSG:32628").to_crs("EPSG:4083")
                elif c.crs.to_epsg() != 4083:
                    c = c.to_crs("EPSG:4083")
                c = c[c.geometry.intersects(search_clip)].copy()
                if len(c):
                    c["codmun"] = codmun
                    c["municipio"] = cfg["name"]
                    cla_list.append(c)
            except Exception as exc:
                print(f"  [WARN] Failed reading CLA from {cla_path}: {exc}")

        loaded_names.append(f"{codmun}_{cfg['name']}")

    blds = gpd.GeoDataFrame(pd.concat(blds_list, ignore_index=True), crs="EPSG:4083") if blds_list else gpd.GeoDataFrame(geometry=[], crs="EPSG:4083")
    parcels = gpd.GeoDataFrame(pd.concat(parcels_list, ignore_index=True), crs="EPSG:4083") if parcels_list else gpd.GeoDataFrame(geometry=[], crs="EPSG:4083")
    cla = gpd.GeoDataFrame(pd.concat(cla_list, ignore_index=True), crs="EPSG:4083") if cla_list else gpd.GeoDataFrame(geometry=[], crs="EPSG:4083")

    if len(blds):
        blds["area_m2"] = blds.geometry.area
        # Parse beginning year if present (e.g. "1989-01-01T00:00:00" or "1989")
        def _parse_yr(val: Any) -> Optional[int]:
            if val is None or (isinstance(val, float) and math.isnan(val)):
                return None
            m = re.search(r"(1[89]\d{2}|20\d{2})", str(val))
            return int(m.group(1)) if m else None

        if "beginning" in blds.columns:
            blds["construction_year"] = blds["beginning"].apply(_parse_yr)
        else:
            blds["construction_year"] = None

    return blds, parcels, cla, loaded_names


def build_deduplicated_search_circles(
    seed_points_4083: List[Point],
    search_radius_m: float = 200.0,
    cover_radius_m: float = 175.0,
) -> List[Dict[str, Any]]:
    """Greedy set-cover clustering of building/VV centroids into minimal search circles."""
    if not seed_points_4083:
        return []

    coords = [(float(p.x), float(p.y)) for p in seed_points_4083]
    n = len(coords)
    uncovered = set(range(n))
    circles: List[Dict[str, Any]] = []

    while uncovered:
        best_idx = -1
        best_covered: List[int] = []
        for idx in uncovered:
            x0, y0 = coords[idx]
            cov = [
                j
                for j in uncovered
                if (coords[j][0] - x0) ** 2 + (coords[j][1] - y0) ** 2 <= cover_radius_m ** 2
            ]
            if len(cov) > len(best_covered):
                best_covered = cov
                best_idx = idx
        # Recenter circle on centroid of its covered cluster, verify all covered still within cover_radius_m
        cx = sum(coords[j][0] for j in best_covered) / len(best_covered)
        cy = sum(coords[j][1] for j in best_covered) / len(best_covered)
        if all((coords[j][0] - cx) ** 2 + (coords[j][1] - cy) ** 2 <= (search_radius_m - 15.0) ** 2 for j in best_covered):
            center_x, center_y = cx, cy
        else:
            center_x, center_y = coords[best_idx]

        # Also absorb any remaining uncovered points within (search_radius_m - 15) of recentered circle
        newly_covered = [
            j
            for j in list(uncovered)
            if (coords[j][0] - center_x) ** 2 + (coords[j][1] - center_y) ** 2 <= (search_radius_m - 15.0) ** 2
        ]
        for j in newly_covered:
            uncovered.discard(j)

        pt_wgs = gpd.GeoSeries([Point(center_x, center_y)], crs="EPSG:4083").to_crs("EPSG:4326").iloc[0]
        circles.append(
            {
                "circle_id": len(circles) + 1,
                "x_4083": round(center_x, 2),
                "y_4083": round(center_y, 2),
                "lat": round(float(pt_wgs.y), 6),
                "lon": round(float(pt_wgs.x), 6),
                "radius_m": float(search_radius_m),
                "seed_count": len(newly_covered),
            }
        )

    return circles


def query_places_lodging(
    circles: List[Dict[str, Any]],
    api_key: str,
    cache_path: Path,
    skip_places: bool = False,
) -> Tuple[List[Dict[str, Any]], int]:
    """Query Google Maps Places API (New) `searchNearby` for `lodging` across search circles."""
    cache = load_json_cache(cache_path)
    api_calls = 0
    places_by_id: Dict[str, Dict[str, Any]] = {}
    url = "https://places.googleapis.com/v1/places:searchNearby"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": PLACES_FIELD_MASK,
        "X-Goog-Maps-Solution-ID": SOLUTION_HEADER,
    }

    for c in circles:
        ckey = f"{c['lat']:.5f},{c['lon']:.5f},r={int(c['radius_m'])},lodging"
        if ckey in cache:
            resp = cache[ckey]
        elif skip_places:
            continue
        else:
            body = {
                "includedTypes": ["lodging"],
                "maxResultCount": 20,
                "locationRestriction": {
                    "circle": {
                        "center": {"latitude": c["lat"], "longitude": c["lon"]},
                        "radius": c["radius_m"],
                    }
                },
            }
            status, data = _http_json(url, method="POST", headers=headers, body_obj=body, secret=api_key)
            api_calls += 1
            if status in (400, 403, 429):
                err_msg = _scrub_secret(json.dumps(data, ensure_ascii=False)[:400], api_key)
                raise RuntimeError(f"Places API returned HTTP {status} (stopping immediately, no retry): {err_msg}")
            if status != 200:
                print(f"  [WARN] Circle {c['circle_id']} returned HTTP {status}: {_scrub_secret(str(data)[:200], api_key)}")
                continue
            resp = {"http_status": status, "places": data.get("places") or []}
            cache[ckey] = resp
            save_json_cache(cache_path, cache, secret=api_key)
            time.sleep(0.15)

        for pl in resp.get("places") or []:
            pid = pl.get("id")
            if not pid:
                continue
            if pid not in places_by_id:
                loc = pl.get("location") or {}
                photos = pl.get("photos") or []
                places_by_id[pid] = {
                    "place_id": pid,
                    "display_name": (pl.get("displayName") or {}).get("text", ""),
                    "lat": loc.get("latitude"),
                    "lon": loc.get("longitude"),
                    "primary_type": pl.get("primaryType", ""),
                    "types": pl.get("types") or [],
                    "business_status": pl.get("businessStatus", ""),
                    "formatted_address": pl.get("formattedAddress", ""),
                    "website_uri": pl.get("websiteUri", ""),
                    "google_maps_uri": pl.get("googleMapsUri", ""),
                    "photo_names": [p.get("name", "") for p in photos[:3] if p.get("name")],
                    "photo_count": len(photos),
                    "found_in_circle": c["circle_id"],
                }

    return list(places_by_id.values()), api_calls


def download_exterior_media(
    case_slug: str,
    lat: float,
    lon: float,
    photo_names: List[str],
    api_key: str,
    media_dir: Path,
    sv_meta_cache: Dict[str, Any],
    sv_meta_cache_path: Path,
    skip_media: bool = False,
) -> Dict[str, Any]:
    """Check Street View metadata ($0, cached), download 1 oriented Street View JPG + up to 2 Places Photos."""
    media_dir.mkdir(parents=True, exist_ok=True)
    result: Dict[str, Any] = {
        "sv_status": "SKIPPED" if skip_media else "NONE",
        "sv_date": "",
        "sv_dist_m": None,
        "sv_heading": None,
        "sv_jpg": "",
        "place_photos": [],
    }
    if skip_media or not api_key:
        return result

    # 1. Street View Metadata ($0, cached by rounded coords; never persists pano_id)
    sv_key = f"{lat:.5f},{lon:.5f}"
    if sv_key in sv_meta_cache:
        sv_http, sv_data = 200, sv_meta_cache[sv_key]
    else:
        sv_meta_url = (
            f"https://maps.googleapis.com/maps/api/streetview/metadata?"
            f"location={lat:.6f},{lon:.6f}&radius=100&source=outdoor&key={urllib.parse.quote(api_key)}"
        )
        sv_http, sv_data = _http_json(sv_meta_url, headers={"X-Goog-Maps-Solution-ID": SOLUTION_HEADER}, secret=api_key)
        if sv_http in (400, 403, 429):
            raise RuntimeError(f"Street View Metadata HTTP {sv_http} (stopping, no retry)")
        if sv_http == 200:
            # Strip pano_id before caching per GMP TOS
            clean_meta = {k: v for k, v in sv_data.items() if k != "pano_id"}
            sv_meta_cache[sv_key] = clean_meta
            save_json_cache(sv_meta_cache_path, sv_meta_cache, secret=api_key)

    sv_api_status = sv_data.get("status", "")
    result["sv_status"] = sv_api_status
    if sv_http == 200 and sv_api_status == "OK" and sv_data.get("location"):
        sv_lat = float(sv_data["location"]["lat"])
        sv_lon = float(sv_data["location"]["lng"])
        sv_dist = round(_haversine_m(lat, lon, sv_lat, sv_lon), 1)
        hdg = round(bearing_deg(sv_lat, sv_lon, lat, lon), 1)
        result["sv_date"] = sv_data.get("date", "")
        result["sv_dist_m"] = sv_dist
        result["sv_heading"] = hdg

        sv_jpg = media_dir / f"{case_slug}_sv.jpg"
        if not sv_jpg.exists() or sv_jpg.stat().st_size < 2000:
            sv_img_url = (
                f"https://maps.googleapis.com/maps/api/streetview?"
                f"size=640x480&location={sv_lat:.6f},{sv_lon:.6f}&heading={hdg:.1f}&pitch=5&fov=75&source=outdoor"
                f"&key={urllib.parse.quote(api_key)}"
            )
            req = urllib.request.Request(
                sv_img_url,
                headers={"User-Agent": USER_AGENT, "X-Goog-Maps-Solution-ID": SOLUTION_HEADER},
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    if resp.status == 200:
                        sv_jpg.write_bytes(resp.read())
            except urllib.error.HTTPError as exc:
                if exc.code in (400, 403, 429):
                    raise RuntimeError(f"Street View Static HTTP {exc.code} (stopping, no retry)")
                print(f"  [WARN] Street View image HTTP {exc.code} for {case_slug}")
        if sv_jpg.exists() and sv_jpg.stat().st_size >= 2000:
            result["sv_jpg"] = str(sv_jpg)

    # 2. Places Photos (up to 2 exterior photos)
    for idx, pname in enumerate(photo_names[:2]):
        p_jpg = media_dir / f"{case_slug}_place_{idx}.jpg"
        if not p_jpg.exists() or p_jpg.stat().st_size < 2000:
            p_url = f"https://places.googleapis.com/v1/{pname}/media?maxWidthPx=800&key={urllib.parse.quote(api_key)}"
            req = urllib.request.Request(
                p_url,
                headers={"User-Agent": USER_AGENT, "X-Goog-Maps-Solution-ID": SOLUTION_HEADER},
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    if resp.status == 200:
                        p_jpg.write_bytes(resp.read())
            except urllib.error.HTTPError as exc:
                if exc.code in (400, 403, 429):
                    raise RuntimeError(f"Places Photo HTTP {exc.code} (stopping, no retry)")
                print(f"  [WARN] Places photo HTTP {exc.code} for {case_slug}")
            except Exception as exc:
                print(f"  [WARN] Places photo download failed for {case_slug}: {_scrub_secret(str(exc), api_key)}")
        if p_jpg.exists() and p_jpg.stat().st_size >= 2000:
            result["place_photos"].append(str(p_jpg))

    return result


def deduplicate_places(
    places_in_scope: List[Dict[str, Any]],
    blds_gdf: gpd.GeoDataFrame,
) -> List[Dict[str, Any]]:
    """Cluster duplicate Google Maps / OTA pins referring to the same lodging property."""
    if not places_in_scope:
        return []

    enriched = []
    for pl in places_in_scope:
        pt = gpd.GeoSeries([Point(pl["lon"], pl["lat"])], crs="EPSG:4326").to_crs("EPSG:4083").iloc[0]
        min_bld_dist = float(blds_gdf.geometry.distance(pt).min()) if len(blds_gdf) else 9999.0
        enriched.append({"pl": pl, "pt": pt, "min_bld_dist": min_bld_dist})

    # Prefer pins with photos or closest to an actual building as cluster anchors
    enriched.sort(
        key=lambda x: (
            0 if x["min_bld_dist"] <= 15.0 else 1,
            -int(x["pl"].get("photo_count") or 0),
            x["min_bld_dist"],
        )
    )

    clusters: List[List[Dict[str, Any]]] = []
    for item in enriched:
        placed = False
        for cl in clusters:
            anchor = cl[0]
            dist_m = float(item["pt"].distance(anchor["pt"]))
            sim = name_similarity(item["pl"]["display_name"], anchor["pl"]["display_name"])
            if (dist_m <= 100.0 and sim >= 0.75) or (dist_m <= 15.0 and sim >= 0.40):
                cl.append(item)
                placed = True
                break
        if not placed:
            clusters.append([item])

    merged_places: List[Dict[str, Any]] = []
    for cl in clusters:
        # Primary pin: prefer one closest to a real building (<= 15 m), breaking ties by photo count
        best = cl[0]
        # Aggregate photos, websites, and alternate pins from all merged duplicates
        all_photos: List[str] = []
        total_photo_count = 0
        all_websites: List[str] = []
        all_gmaps: List[str] = []
        all_place_ids: List[str] = []
        alt_coords: List[str] = []
        best_name = best["pl"]["display_name"]
        for member in cl:
            mp = member["pl"]
            all_place_ids.append(mp["place_id"])
            if mp["photo_count"] > total_photo_count:
                total_photo_count = mp["photo_count"]
            for ph in mp.get("photo_names") or []:
                if ph not in all_photos:
                    all_photos.append(ph)
            if mp.get("website_uri") and mp["website_uri"] not in all_websites:
                all_websites.append(mp["website_uri"])
            if mp.get("google_maps_uri") and mp["google_maps_uri"] not in all_gmaps:
                all_gmaps.append(mp["google_maps_uri"])
            if len(mp["display_name"]) < len(best_name) and normalize_name(mp["display_name"]):
                best_name = mp["display_name"]
            if member is not best:
                d_alt = round(float(member["pt"].distance(best["pt"])), 1)
                if d_alt >= 5.0:
                    alt_coords.append(f"{mp['lat']:.6f},{mp['lon']:.6f} ({d_alt}m)")

        primary = dict(best["pl"])
        primary["display_name"] = best_name
        primary["photo_names"] = all_photos[:3]
        primary["photo_count"] = total_photo_count
        primary["website_uri"] = " | ".join(all_websites[:4])
        primary["google_maps_uri"] = all_gmaps[0] if all_gmaps else primary["google_maps_uri"]
        primary["merged_places_count"] = len(cl)
        primary["alt_pin_coords"] = "; ".join(sorted(set(alt_coords)))
        primary["all_pts_4083"] = [m["pt"] for m in cl]
        merged_places.append(primary)

    return merged_places


def resolve_entities(
    places_in_scope: List[Dict[str, Any]],
    vv_in_scope: gpd.GeoDataFrame,
    vv_halo: gpd.GeoDataFrame,
    blds_gdf: gpd.GeoDataFrame,
) -> List[Dict[str, Any]]:
    """Merge deduplicated Google Maps lodging listings with official Gobierno de Canarias VV records."""
    deduped_places = deduplicate_places(places_in_scope, blds_gdf)
    records: List[Dict[str, Any]] = []
    matched_vv_ids = set()

    # Match each deduplicated Google Maps listing against VV halo (within 110 m of any merged pin)
    for pl in deduped_places:
        plat, plon = pl["lat"], pl["lon"]
        pt_4083 = gpd.GeoSeries([Point(plon, plat)], crs="EPSG:4326").to_crs("EPSG:4083").iloc[0]
        candidate_pts = pl.get("all_pts_4083") or [pt_4083]

        best_vv = None
        best_score = -1.0
        best_dist = 9999.0
        best_sim = 0.0

        for _, vr in vv_halo.iterrows():
            v_id = str(vr.get("id") or "")
            if v_id in matched_vv_ids:
                continue
            dist_m = min(float(cpt.distance(vr.geometry)) for cpt in candidate_pts)
            if dist_m > 110.0:
                continue
            v_name = str(vr.get("nombre") or "")
            sim = name_similarity(pl["display_name"], v_name)
            # Combined match logic:
            # 1) Strong name similarity (>= 0.55) within 110 m
            # 2) Very close proximity (<= 35 m) even when VV has corporate/generic name ("Sin Denominacion")
            is_match = (dist_m <= 110.0 and sim >= 0.55) or (dist_m <= 35.0)
            if is_match:
                score = sim * 2.0 + (1.0 - dist_m / 110.0)
                if score > best_score:
                    best_score = score
                    best_vv = vr
                    best_dist = dist_m
                    best_sim = sim

        if best_vv is not None:
            v_id = str(best_vv.get("id") or "")
            matched_vv_ids.add(v_id)
            records.append(
                {
                    "listing_status": "registered_and_listed",
                    "display_name": pl["display_name"],
                    "lat": float(plat),
                    "lon": float(plon),
                    "pt_4083": pt_4083,
                    "place_id": pl["place_id"],
                    "place_primary_type": pl["primary_type"],
                    "place_business_status": pl["business_status"],
                    "place_address": pl["formatted_address"],
                    "website_uri": pl["website_uri"],
                    "google_maps_uri": pl["google_maps_uri"],
                    "photo_names": pl["photo_names"],
                    "photo_count": pl["photo_count"],
                    "merged_places_count": pl.get("merged_places_count", 1),
                    "alt_pin_coords": pl.get("alt_pin_coords", ""),
                    "vv_id": v_id,
                    "vv_name": str(best_vv.get("nombre") or ""),
                    "vv_address": str(best_vv.get("direccion") or ""),
                    "vv_localidad": str(best_vv.get("localidad") or ""),
                    "vv_municipio": str(best_vv.get("municipio") or ""),
                    "vv_plazas": int(best_vv["plazas"]) if pd.notna(best_vv.get("plazas")) else None,
                    "vv_lat": float(best_vv["lat"]) if pd.notna(best_vv.get("lat")) else None,
                    "vv_lon": float(best_vv["lon"]) if pd.notna(best_vv.get("lon")) else None,
                    "vv_match_dist_m": round(best_dist, 1),
                    "vv_name_sim": round(best_sim, 3),
                }
            )
        else:
            records.append(
                {
                    "listing_status": "shadow_unregistered",
                    "display_name": pl["display_name"],
                    "lat": float(plat),
                    "lon": float(plon),
                    "pt_4083": pt_4083,
                    "place_id": pl["place_id"],
                    "place_primary_type": pl["primary_type"],
                    "place_business_status": pl["business_status"],
                    "place_address": pl["formatted_address"],
                    "website_uri": pl["website_uri"],
                    "google_maps_uri": pl["google_maps_uri"],
                    "photo_names": pl["photo_names"],
                    "photo_count": pl["photo_count"],
                    "merged_places_count": pl.get("merged_places_count", 1),
                    "alt_pin_coords": pl.get("alt_pin_coords", ""),
                    "vv_id": "",
                    "vv_name": "",
                    "vv_address": "",
                    "vv_localidad": "",
                    "vv_municipio": "",
                    "vv_plazas": None,
                    "vv_lat": None,
                    "vv_lon": None,
                    "vv_match_dist_m": None,
                    "vv_name_sim": None,
                }
            )

    # Add remaining unmatched official VV records inside ENP + buffer
    for _, vr in vv_in_scope.iterrows():
        v_id = str(vr.get("id") or "")
        if v_id in matched_vv_ids:
            continue
        v_name = str(vr.get("nombre") or "")
        label = v_name if v_name and v_name.lower() != "sin denominacion" else f"VV {v_id} ({vr.get('direccion', '')})"
        records.append(
            {
                "listing_status": "registered_only",
                "display_name": label,
                "lat": float(vr["lat"]),
                "lon": float(vr["lon"]),
                "pt_4083": vr.geometry,
                "place_id": "",
                "place_primary_type": "",
                "place_business_status": "",
                "place_address": "",
                "website_uri": "",
                "google_maps_uri": f"https://www.google.com/maps/search/?api=1&query={float(vr['lat']):.6f},{float(vr['lon']):.6f}",
                "photo_names": [],
                "photo_count": 0,
                "merged_places_count": 0,
                "alt_pin_coords": "",
                "vv_id": v_id,
                "vv_name": v_name,
                "vv_address": str(vr.get("direccion") or ""),
                "vv_localidad": str(vr.get("localidad") or ""),
                "vv_municipio": str(vr.get("municipio") or ""),
                "vv_plazas": int(vr["plazas"]) if pd.notna(vr.get("plazas")) else None,
                "vv_lat": float(vr["lat"]),
                "vv_lon": float(vr["lon"]),
                "vv_match_dist_m": 0.0,
                "vv_name_sim": 1.0,
            }
        )

    return records


def attribute_cla_and_catastro(
    rec: Dict[str, Any],
    enp_name: str,
    enp_cat: str,
    enp_code: str,
    enp_geom,
    cla_gdf: gpd.GeoDataFrame,
    parcels_gdf: gpd.GeoDataFrame,
    blds_gdf: gpd.GeoDataFrame,
    stage2_gdf: Optional[gpd.GeoDataFrame],
    agripool_gdf: Optional[gpd.GeoDataFrame],
    ovc_cache: Dict[str, Any],
    ovc_cache_path: Path,
    skip_ovc: bool = False,
) -> Dict[str, Any]:
    """Exact reverse join: listing point -> CLA zoning + Catastro parcel + Catastro building(s) + OVC."""
    pt: Point = rec["pt_4083"]
    dist_enp_m = round(float(pt.distance(enp_geom)), 1)

    # 1. Exact CLA point-in-polygon (fallback nearest <= 15 m if on boundary)
    cla_zone = ""
    cla_plan = ""
    cla_muni = ""
    if len(cla_gdf):
        hits = cla_gdf[cla_gdf.geometry.contains(pt)]
        if len(hits) == 0:
            dists = cla_gdf.geometry.distance(pt)
            min_idx = dists.idxmin()
            if float(dists.loc[min_idx]) <= 15.0:
                hits = cla_gdf.loc[[min_idx]]
        if len(hits):
            hr = hits.iloc[0]
            for col in ("ETIQUETA", "etiqueta", "CLASE", "clase", "TIPO"):
                if col in hr.index and pd.notna(hr[col]):
                    cla_zone = str(hr[col]).strip()
                    break
            for col in ("TXTPLAN", "txtplan", "PLAN", "plan"):
                if col in hr.index and pd.notna(hr[col]):
                    cla_plan = str(hr[col]).strip()
                    break
            cla_muni = str(hr.get("municipio") or "")

    # 2. Exact Catastro parcel containment (fallback nearest <= 30 m)
    parcel_refcat = ""
    parcel_area_m2: Optional[float] = None
    parcel_dist_m: Optional[float] = None
    parcel_match_type = "none"
    containing_parcel_geom = None

    if len(parcels_gdf):
        p_hits = parcels_gdf[parcels_gdf.geometry.contains(pt)]
        if len(p_hits):
            pr = p_hits.iloc[0]
            parcel_refcat = str(pr.get("nationalCadastralReference") or "").strip()
            parcel_area_m2 = round(float(pr.geometry.area), 1)
            parcel_dist_m = 0.0
            parcel_match_type = "inside_parcel"
            containing_parcel_geom = pr.geometry
        else:
            p_dists = parcels_gdf.geometry.distance(pt)
            min_idx = p_dists.idxmin()
            md = float(p_dists.loc[min_idx])
            if md <= 30.0:
                pr = parcels_gdf.loc[min_idx]
                parcel_refcat = str(pr.get("nationalCadastralReference") or "").strip()
                parcel_area_m2 = round(float(pr.geometry.area), 1)
                parcel_dist_m = round(md, 1)
                parcel_match_type = "nearest_parcel"
                containing_parcel_geom = pr.geometry

    # 3. Exact Catastro building attribution (same-parcel priority + list all buildings within 50 m)
    nearby_blds: List[Dict[str, Any]] = []
    if len(blds_gdf):
        b_dists = blds_gdf.geometry.distance(pt)
        near_mask = b_dists <= 50.0
        for idx, br in blds_gdf[near_mask].iterrows():
            d = round(float(b_dists.loc[idx]), 1)
            ref = str(br.get("reference") or "").strip()
            in_same_parcel = bool(
                (parcel_refcat and ref == parcel_refcat)
                or (containing_parcel_geom is not None and br.geometry.centroid.within(containing_parcel_geom))
            )
            yr_val = br.get("construction_year")
            yr_int = int(yr_val) if pd.notna(yr_val) else None
            fl_raw = br.get("numberOfFloorsAboveGround")
            fl_int = None
            if pd.notna(fl_raw) and str(fl_raw).strip() != "":
                try:
                    fl_int = int(float(str(fl_raw).strip()))
                except ValueError:
                    fl_int = None
            nearby_blds.append(
                {
                    "refcat": ref,
                    "dist_m": d,
                    "same_parcel": in_same_parcel,
                    "current_use": str(br.get("currentUse") or ""),
                    "area_m2": round(float(br.get("area_m2") or br.geometry.area), 1),
                    "year": yr_int,
                    "floors": fl_int,
                    "municipio": str(br.get("municipio") or ""),
                }
            )
        # Sort: exact containment/very close first, preferring same_parcel when within 25 m
        nearby_blds.sort(key=lambda x: (0 if x["dist_m"] <= 5.0 else (1 if (x["same_parcel"] and x["dist_m"] <= 30.0) else 2), x["dist_m"]))

    primary_bld = nearby_blds[0] if nearby_blds else None
    distinct_refs_35m = []
    for nb in nearby_blds:
        if nb["dist_m"] <= 35.0 and nb["refcat"] and nb["refcat"] not in distinct_refs_35m:
            distinct_refs_35m.append(nb["refcat"])

    ambiguous_multi_bld = len(distinct_refs_35m) >= 2

    # 4. Query Catastro OVC Consulta_DNPRC for primary REFCAT + any secondary REFCAT within 35 m
    ovc_targets = list(distinct_refs_35m)
    if parcel_refcat and parcel_refcat not in ovc_targets:
        ovc_targets.insert(0, parcel_refcat)
    if primary_bld and primary_bld["refcat"] and primary_bld["refcat"] not in ovc_targets:
        ovc_targets.insert(0, primary_bld["refcat"])

    ovc_results: Dict[str, Dict[str, Any]] = {}
    for ref in ovc_targets[:4]:
        if ref in ovc_cache:
            ovc_results[ref] = ovc_cache[ref]
        elif not skip_ovc:
            ovc_data = fetch_catastro_ovc(ref)
            ovc_cache[ref] = ovc_data
            save_json_cache(ovc_cache_path, ovc_cache)
            ovc_results[ref] = ovc_data
            time.sleep(0.25)

    primary_ref = primary_bld["refcat"] if primary_bld else parcel_refcat
    primary_ovc = ovc_results.get(primary_ref, {}) if primary_ref else {}

    def _summarize_lcons(ovc_d: Dict[str, Any]) -> Tuple[str, bool, bool]:
        units = ovc_d.get("lcons") or []
        parts = []
        has_viv = False
        has_dep = False
        for u in units:
            lcd = str(u.get("lcd") or "").strip().upper()
            area = str(u.get("area_m2") or "").strip()
            fl = str(u.get("floor") or "").strip()
            if "VIVIENDA" in lcd:
                has_viv = True
            if "DEPORTIVO" in lcd or "PISCINA" in lcd:
                has_dep = True
            parts.append(f"{lcd}({area}m2,p{fl})")
        return "; ".join(parts), has_viv, has_dep

    ovc_lcons_summary, ovc_has_vivienda, ovc_has_deportivo = _summarize_lcons(primary_ovc)

    # Determine newest construction year strictly for primary + same-parcel / <=25 m buildings
    all_years: List[int] = []
    for nb in nearby_blds:
        if (nb["same_parcel"] or nb["dist_m"] <= 25.0) and nb["year"]:
            all_years.append(nb["year"])
    primary_year: Optional[int] = None
    if primary_ovc.get("construction_year") and str(primary_ovc["construction_year"]).isdigit():
        primary_year = int(str(primary_ovc["construction_year"]))
        all_years.append(primary_year)
    elif primary_bld and primary_bld["year"]:
        primary_year = primary_bld["year"]
    newest_cluster_year = max(all_years) if all_years else primary_year

    # 5. Forward pipeline cross-check (Stage 2 unmapped detections & Stage 0b AgriPool)
    stage2_hits = 0
    stage2_max_m2 = 0.0
    if stage2_gdf is not None and len(stage2_gdf):
        s2d = stage2_gdf.geometry.distance(pt)
        s2m = stage2_gdf[s2d <= 40.0]
        stage2_hits = int(len(s2m))
        if stage2_hits:
            stage2_max_m2 = round(float(s2m.geometry.area.max()), 1)

    agripool_hit = False
    agripool_m2 = 0.0
    if agripool_gdf is not None and len(agripool_gdf):
        apd = agripool_gdf.geometry.distance(pt)
        apm = agripool_gdf[apd <= 40.0]
        if len(apm):
            agripool_hit = True
            if "max_pool_m2" in apm.columns:
                agripool_m2 = round(float(apm["max_pool_m2"].max()), 1)

    # 6. Orphan / Misplaced Pin Detection & Deterministic Compliance Red Flags
    ovc_built_num = int(str(primary_ovc.get("built_total_m2") or "0")) if str(primary_ovc.get("built_total_m2") or "").isdigit() else 0
    is_orphan_pin = bool(
        rec["listing_status"] == "shadow_unregistered"
        and (primary_bld is None or primary_bld["dist_m"] > 35.0)
        and stage2_hits == 0
        and ovc_built_num == 0
    )
    effective_status = "suspected_misplaced_pin" if is_orphan_pin else rec["listing_status"]

    flag_in_enp_core = dist_enp_m == 0.0
    flag_shadow_vv = effective_status == "shadow_unregistered"

    bld_use_str = (primary_bld["current_use"] if primary_bld else "").lower()
    ovc_use_str = str(primary_ovc.get("use") or "").lower()
    flag_agri_disguise = bool(
        (not is_orphan_pin)
        and ("agriculture" in bld_use_str or "agrario" in ovc_use_str)
        and (
            effective_status in ("registered_and_listed", "registered_only", "shadow_unregistered")
            or ovc_has_vivienda
        )
    )
    flag_post_1994 = bool(
        (not is_orphan_pin)
        and (
            (newest_cluster_year is not None and newest_cluster_year > 1994)
            or (stage2_hits > 0 and stage2_max_m2 >= 25.0)
        )
    )
    flag_post_2017 = bool((not is_orphan_pin) and newest_cluster_year is not None and newest_cluster_year > 2017)

    # Risk score (before visual CEE flag is added)
    if is_orphan_pin:
        risk_score = 15
    else:
        risk_score = 0
        risk_score += 25 if flag_in_enp_core else 10
        if flag_shadow_vv:
            risk_score += 25
        if flag_agri_disguise:
            risk_score += 20
        if flag_post_1994:
            risk_score += 20
        if flag_post_2017:
            risk_score += 5

    # Secondary buildings summary string for table/QGIS inspection
    sec_summary_parts = []
    for nb in nearby_blds:
        if nb["dist_m"] <= 35.0:
            od = ovc_results.get(nb["refcat"], {})
            oy = od.get("construction_year") or nb["year"] or "?"
            ou = od.get("use") or nb["current_use"] or "?"
            sec_summary_parts.append(f"{nb['refcat']}({nb['dist_m']}m,{ou},{oy},{nb['area_m2']}m2)")

    lat, lon = rec["lat"], rec["lon"]
    idcan_url = (
        f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326"
        f"&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    )
    ge3d_url = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},150a,260d,35y,0h,45t,0r"
    catastro_url = (
        f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={primary_ref}"
        if primary_ref
        else ""
    )

    municipio_final = (
        (primary_bld["municipio"] if primary_bld and primary_bld["municipio"] else "")
        or rec["vv_municipio"]
        or cla_muni
    )

    return {
        "enp_code": enp_code,
        "enp_name": enp_name,
        "enp_cat": enp_cat,
        "dist_enp_m": dist_enp_m,
        "municipio": municipio_final,
        "listing_status": effective_status,
        "display_name": rec["display_name"],
        "merged_places_count": rec.get("merged_places_count", 1),
        "alt_pin_coords": rec.get("alt_pin_coords", ""),
        "lat": round(lat, 7),
        "lon": round(lon, 7),
        "cla_zone": cla_zone,
        "cla_plan": cla_plan,
        "parcel_refcat": parcel_refcat,
        "parcel_area_m2": parcel_area_m2,
        "parcel_dist_m": parcel_dist_m,
        "parcel_match_type": parcel_match_type,
        "bld_refcat": primary_ref,
        "bld_dist_m": primary_bld["dist_m"] if primary_bld else None,
        "bld_current_use": primary_bld["current_use"] if primary_bld else "",
        "bld_area_m2": primary_bld["area_m2"] if primary_bld else None,
        "bld_year": primary_year,
        "newest_cluster_year": newest_cluster_year,
        "ambiguous_multi_bld": ambiguous_multi_bld,
        "nearby_blds_35m": " | ".join(sec_summary_parts),
        "ovc_address": fix_catastro_encoding(str(primary_ovc.get("address") or "")),
        "ovc_use": str(primary_ovc.get("use") or ""),
        "ovc_built_m2": str(primary_ovc.get("built_total_m2") or ""),
        "ovc_parcel_m2": str(primary_ovc.get("parcel_area_m2") or ""),
        "ovc_has_vivienda": ovc_has_vivienda,
        "ovc_has_deportivo": ovc_has_deportivo,
        "ovc_lcons": ovc_lcons_summary,
        "vv_id": rec["vv_id"],
        "vv_name": rec["vv_name"],
        "vv_address": rec["vv_address"],
        "vv_localidad": rec["vv_localidad"],
        "vv_plazas": rec["vv_plazas"],
        "vv_match_dist_m": rec["vv_match_dist_m"],
        "vv_name_sim": rec["vv_name_sim"],
        "place_id": rec["place_id"],
        "place_primary_type": rec["place_primary_type"],
        "place_address": rec["place_address"],
        "website_uri": rec["website_uri"],
        "google_maps_uri": rec["google_maps_uri"],
        "photo_count": rec["photo_count"],
        "stage2_hits_40m": stage2_hits,
        "stage2_max_m2": stage2_max_m2,
        "agripool_hit_40m": agripool_hit,
        "agripool_max_m2": agripool_m2,
        "flag_in_enp_core": flag_in_enp_core,
        "flag_shadow_vv": flag_shadow_vv,
        "flag_agri_disguise": flag_agri_disguise,
        "flag_post_1994": flag_post_1994,
        "flag_post_2017": flag_post_2017,
        "flag_unfinished_no_cee": "MISPLACED_PIN" if is_orphan_pin else "PENDING_VISUAL_REVIEW",
        "visual_review_note": "",
        "risk_score": risk_score,
        "idcan_url": idcan_url,
        "ge3d_url": ge3d_url,
        "catastro_url": catastro_url,
        "photo_names": rec["photo_names"],
        "ovc_cluster_detail": ovc_results,
        "geometry": pt,
    }


def load_to_postgis(gpkg_path: Path, table_name: str = "tenerife_coast.enp_vacation_audit") -> None:
    pg_conn = "PG:host=localhost port=5432 dbname=urban_aerial_police user=postgres active_schema=tenerife_coast"
    cmd = [
        OGR2OGR,
        "-f", "PostgreSQL",
        pg_conn,
        str(gpkg_path),
        "enp_vacation_audit",
        "-nln", table_name,
        "-overwrite",
        "-lco", "GEOMETRY_NAME=geom",
        "-lco", "SPATIAL_INDEX=GIST",
        "-t_srs", "EPSG:4083",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ogr2ogr PostGIS load failed: {res.stderr or res.stdout}")
    print(f"Loaded PostGIS table: {table_name}")


def load_cached_enp_result(enp_name: str) -> Optional[Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]]:
    """Load previously completed ENP audit rows & search circles from disk (0 API/OVC/media work)."""
    enp_slug = slugify(enp_name)
    json_path = OUT_ROOT / f"enp_vacation_audit_{enp_slug}.json"
    gpkg_path = OUT_ROOT / f"enp_vacation_audit_{enp_slug}.gpkg"
    if not json_path.exists() or not gpkg_path.exists():
        return None
    try:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        visual_overrides = load_json_cache(OUT_ROOT / "visual_review_overrides.json")
        rows = []
        for r in payload.get("records") or []:
            pt = gpd.GeoSeries([Point(float(r["lon"]), float(r["lat"]))], crs="EPSG:4326").to_crs("EPSG:4083").iloc[0]
            rc = dict(r)
            ov = visual_overrides.get(rc.get("bld_refcat", "")) or visual_overrides.get(normalize_name(rc.get("display_name", "")))
            if ov:
                prev_cee = rc.get("flag_unfinished_no_cee")
                if "listing_status" in ov:
                    rc["listing_status"] = ov["listing_status"]
                    if ov["listing_status"] in ("suspected_misplaced_pin", "urban_boundary_overlap"):
                        rc["flag_shadow_vv"] = False
                        rc["flag_agri_disguise"] = False
                        rc["flag_post_1994"] = False
                        rc["flag_post_2017"] = False
                if "flag_unfinished_no_cee" in ov:
                    rc["flag_unfinished_no_cee"] = ov["flag_unfinished_no_cee"]
                    if ov["flag_unfinished_no_cee"] == "CONFIRMED_UNFINISHED" and prev_cee != "CONFIRMED_UNFINISHED":
                        rc["risk_score"] = min(100, int(rc["risk_score"]) + 15)
                if "risk_score" in ov:
                    rc["risk_score"] = int(ov["risk_score"])
                if "visual_review_note" in ov:
                    rc["visual_review_note"] = ov["visual_review_note"]
            rc["geometry"] = pt
            attach_official_cee(rc)
            rows.append(rc)
        circles: List[Dict[str, Any]] = []
        try:
            cgdf = gpd.read_file(gpkg_path, layer="search_circles")
            for _, cr in cgdf.iterrows():
                circles.append(dict(cr))
        except Exception:
            circles = []
        print(f"\n=== Reusing cached ENP audit: {enp_name} ({len(rows)} entities, {len(circles)} circles; 0 rework) ===")
        return rows, circles
    except Exception as exc:
        print(f"  [WARN] Could not reuse cached ENP '{enp_name}': {exc}")
        return None


def audit_single_enp(
    enp_row: pd.Series,
    vv_all: gpd.GeoDataFrame,
    stage2_gdf: Optional[gpd.GeoDataFrame],
    agripool_gdf: Optional[gpd.GeoDataFrame],
    api_key: str,
    buffer_m: float,
    search_radius_m: float,
    skip_places: bool,
    skip_ovc: bool,
    skip_media: bool,
    sr_only_buffer: bool = True,
    media_min_risk: int = 45,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    enp_name = str(enp_row["nombre"])
    enp_cat = str(enp_row["categoria"])
    enp_code = str(enp_row["codigo"])
    enp_geom = make_valid(enp_row.geometry)
    enp_buf = enp_geom.buffer(buffer_m)
    enp_slug = slugify(enp_name)

    print(f"\n=== Auditing ENP: {enp_name} ({enp_code}, {enp_cat}, {enp_geom.area/10000:.1f} ha) ===")

    # Step 1: Load full municipal Catastro + CLA
    blds, parcels, cla, loaded_munis = load_enp_municipal_context(enp_geom, buffer_m)
    sr_union = None
    if sr_only_buffer and len(cla):
        et_col = next((c for c in ("ETIQUETA", "etiqueta", "CLASE", "clase") if c in cla.columns), None)
        if et_col:
            sr_cla = cla[cla[et_col].astype(str).str.upper().str.startswith("SR")]
            if len(sr_cla):
                sr_union = unary_union(sr_cla.geometry)

    if len(blds):
        b_buf = blds[blds.geometry.intersects(enp_buf)]
        if sr_only_buffer and sr_union is not None:
            blds_in_buf = b_buf[b_buf.geometry.intersects(enp_geom) | b_buf.geometry.intersects(sr_union)].copy()
        else:
            blds_in_buf = b_buf.copy()
    else:
        blds_in_buf = blds

    vv_buf = vv_all[vv_all.geometry.intersects(enp_buf)].copy()
    if sr_only_buffer and sr_union is not None and len(vv_buf):
        vv_in_buf = vv_buf[vv_buf.geometry.intersects(enp_geom) | vv_buf.geometry.intersects(sr_union)].copy()
    else:
        vv_in_buf = vv_buf
    vv_halo = vv_all[vv_all.geometry.intersects(enp_geom.buffer(buffer_m + 120.0))].copy()

    print(f"  Municipalities loaded: {', '.join(loaded_munis)}")
    print(f"  Catastro buildings in ENP+SR{int(buffer_m)}m: {len(blds_in_buf)} (total clipped: {len(blds)}, parcels: {len(parcels)}, CLA polys: {len(cla)})")
    print(f"  Official VV registry in ENP+SR{int(buffer_m)}m: {len(vv_in_buf)} (all 50m: {len(vv_buf)}, halo +120m: {len(vv_halo)})")

    seed_points: List[Point] = []
    if len(blds_in_buf):
        seed_points.extend(list(blds_in_buf.geometry.centroid))
    if len(vv_in_buf):
        seed_points.extend(list(vv_in_buf.geometry))

    circles = build_deduplicated_search_circles(seed_points, search_radius_m=search_radius_m)
    print(f"  Deduplicated {int(search_radius_m)} m search circles: {len(circles)} (from {len(seed_points)} seed points)")

    if not circles and len(vv_in_buf) == 0:
        print("  -> No buildings or VV inside ENP/SR buffer; skipping.")
        return [], []

    # Step 2: Places API (New) discovery
    places_cache = OUT_ROOT / "cache_places.json"
    raw_places, api_calls = query_places_lodging(circles, api_key, places_cache, skip_places=skip_places)
    print(f"  Places API (New) raw lodging hits: {len(raw_places)} (live API calls made: {api_calls})")

    # Keep only Places strictly inside ENP OR in SR buffer_m
    places_in_scope: List[Dict[str, Any]] = []
    for pl in raw_places:
        if pl["lat"] is None or pl["lon"] is None:
            continue
        pt_4083 = gpd.GeoSeries([Point(pl["lon"], pl["lat"])], crs="EPSG:4326").to_crs("EPSG:4083").iloc[0]
        dist_e = float(pt_4083.distance(enp_geom))
        if dist_e == 0.0:
            places_in_scope.append(pl)
        elif dist_e <= buffer_m:
            if (not sr_only_buffer) or (sr_union is None) or pt_4083.intersects(sr_union):
                places_in_scope.append(pl)
    print(f"  Places within ENP+SR{int(buffer_m)}m: {len(places_in_scope)}")

    # Entity resolution (with Places-to-Places OTA deduplication)
    merged = resolve_entities(places_in_scope, vv_in_buf, vv_halo, blds)
    print(f"  Resolved unique lodging/VV entities: {len(merged)}")

    # Optional verified visual review overrides
    overrides_path = OUT_ROOT / "visual_review_overrides.json"
    visual_overrides = load_json_cache(overrides_path)

    # Step 3 & 4: Reverse join + OVC + Media
    ovc_cache_path = OUT_ROOT / "cache_ovc.json"
    ovc_cache = load_json_cache(ovc_cache_path)
    sv_meta_cache_path = OUT_ROOT / "cache_sv_meta.json"
    sv_meta_cache = load_json_cache(sv_meta_cache_path)

    audited_rows: List[Dict[str, Any]] = []
    for idx, rec in enumerate(merged, start=1):
        row = attribute_cla_and_catastro(
            rec=rec,
            enp_name=enp_name,
            enp_cat=enp_cat,
            enp_code=enp_code,
            enp_geom=enp_geom,
            cla_gdf=cla,
            parcels_gdf=parcels,
            blds_gdf=blds,
            stage2_gdf=stage2_gdf,
            agripool_gdf=agripool_gdf,
            ovc_cache=ovc_cache,
            ovc_cache_path=ovc_cache_path,
            skip_ovc=skip_ovc,
        )
        case_slug = f"{enp_slug}_{idx:02d}_{slugify(row['display_name'])[:28]}"
        row["case_id"] = f"{enp_code}-{idx:02d}"
        # Only download exterior media for non-orphan cases meeting risk threshold (or with Places photos)
        need_media = (not skip_media) and (row["listing_status"] != "suspected_misplaced_pin") and (int(row["risk_score"]) >= media_min_risk or bool(row["photo_names"]))
        media = download_exterior_media(
            case_slug=case_slug,
            lat=row["lat"],
            lon=row["lon"],
            photo_names=row["photo_names"],
            api_key=api_key,
            media_dir=MEDIA_DIR / enp_slug,
            sv_meta_cache=sv_meta_cache,
            sv_meta_cache_path=sv_meta_cache_path,
            skip_media=not need_media,
        )
        row["sv_status"] = media["sv_status"]
        row["sv_date"] = media["sv_date"]
        row["sv_dist_m"] = media["sv_dist_m"]
        row["sv_heading"] = media["sv_heading"]
        row["sv_jpg"] = media["sv_jpg"]
        row["place_photos"] = media["place_photos"]
        if row["flag_unfinished_no_cee"] == "PENDING_VISUAL_REVIEW":
            if not need_media:
                row["flag_unfinished_no_cee"] = "DEFERRED_LOW_RISK"
            elif not media["sv_jpg"] and not media["place_photos"]:
                row["flag_unfinished_no_cee"] = "NO_EXTERIOR_MEDIA"

        # Apply persisted visual review overrides (matched by bld_refcat or normalized display_name)
        ov = visual_overrides.get(row["bld_refcat"]) or visual_overrides.get(normalize_name(row["display_name"]))
        if ov:
            if "listing_status" in ov:
                row["listing_status"] = ov["listing_status"]
                if ov["listing_status"] in ("suspected_misplaced_pin", "urban_boundary_overlap"):
                    row["flag_shadow_vv"] = False
                    row["flag_agri_disguise"] = False
                    row["flag_post_1994"] = False
                    row["flag_post_2017"] = False
            if "flag_unfinished_no_cee" in ov:
                row["flag_unfinished_no_cee"] = ov["flag_unfinished_no_cee"]
                if ov["flag_unfinished_no_cee"] == "CONFIRMED_UNFINISHED":
                    row["risk_score"] = min(100, int(row["risk_score"]) + 15)
            if "risk_score" in ov:
                row["risk_score"] = int(ov["risk_score"])
            if "visual_review_note" in ov:
                row["visual_review_note"] = ov["visual_review_note"]

        attach_official_cee(row)
        audited_rows.append(row)

    # Sort highest risk first, strictly inside ENP first
    audited_rows.sort(key=lambda r: (-int(r["risk_score"]), float(r["dist_enp_m"]), r["display_name"]))
    for rank, r in enumerate(audited_rows, start=1):
        r["rank"] = rank

    # Tag circle geometry rows
    circle_rows = []
    for c in circles:
        c_copy = dict(c)
        c_copy["enp_name"] = enp_name
        c_copy["enp_code"] = enp_code
        c_copy["geometry"] = Point(c["x_4083"], c["y_4083"]).buffer(c["radius_m"])
        circle_rows.append(c_copy)

    # Persist per-ENP checkpoint immediately so reruns never repeat completed ENPs
    write_outputs(
        rows=audited_rows,
        circle_rows=circle_rows,
        out_slug=enp_slug,
        run_label=enp_name,
        api_key=api_key,
        load_pg=False,
        update_master=False,
    )

    return audited_rows, circle_rows


def write_outputs(
    rows: List[Dict[str, Any]],
    circle_rows: List[Dict[str, Any]],
    out_slug: str,
    run_label: str,
    api_key: str,
    load_pg: bool,
    update_master: bool = True,
) -> Tuple[Path, Path, Path]:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    gpkg_path = OUT_ROOT / f"enp_vacation_audit_{out_slug}.gpkg"
    json_path = OUT_ROOT / f"enp_vacation_audit_{out_slug}.json"
    md_path = OUT_ROOT / f"enp_vacation_audit_{out_slug}.md"

    # Global re-ranking across combined rows
    rows_sorted = sorted(rows, key=lambda r: (-int(r["risk_score"]), float(r["dist_enp_m"]), r["enp_name"], r["display_name"]))
    for rank, r in enumerate(rows_sorted, start=1):
        r["rank"] = rank

    # Build clean GPKG attribute table (flatten list/dict columns)
    flat_rows = []
    json_rows = []
    for r in rows_sorted:
        jr = {k: v for k, v in r.items() if k != "geometry"}
        json_rows.append(jr)

        fr = {k: v for k, v in r.items() if k not in ("photo_names", "place_photos", "ovc_cluster_detail")}
        fr["place_photos_csv"] = ";".join(r.get("place_photos") or [])
        flat_rows.append(fr)

    if flat_rows:
        gdf = gpd.GeoDataFrame(flat_rows, geometry="geometry", crs="EPSG:4083")
    else:
        gdf = gpd.GeoDataFrame({"case_id": pd.Series(dtype="str")}, geometry=gpd.GeoSeries([], crs="EPSG:4083"))

    if gpkg_path.exists():
        gpkg_path.unlink()
    gdf.to_file(gpkg_path, layer="enp_vacation_audit", driver="GPKG")

    if circle_rows:
        cgdf = gpd.GeoDataFrame(circle_rows, geometry="geometry", crs="EPSG:4083")
        cgdf.to_file(gpkg_path, layer="search_circles", driver="GPKG")

    if update_master:
        if MASTER_GPKG.exists():
            MASTER_GPKG.unlink()
        gdf.to_file(MASTER_GPKG, layer="enp_vacation_audit", driver="GPKG")
        if circle_rows:
            cgdf.to_file(MASTER_GPKG, layer="search_circles", driver="GPKG")

    payload = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "scope": run_label,
        "count": len(json_rows),
        "records": json_rows,
    }
    json_path.write_text(_scrub_secret(json.dumps(payload, ensure_ascii=False, indent=2), api_key), encoding="utf-8")

    # Markdown report
    lines = [
        f"# Reversed ENP Vacation-Home Audit: {run_label}",
        "",
        f"Generated: `{payload['generated_utc']}` | Total entities: **{len(rows_sorted)}**",
        "",
        "| # | ENP | Status | Name | Dist ENP | CLA | REFCAT (Dist) | Use / OVC | Year (Cluster) | Flags | Risk | Media |",
        "|---:|:---|:---|:---|---:|:---|:---|:---|---:|:---|---:|:---|",
    ]
    for r in rows_sorted:
        flags = []
        if r["flag_in_enp_core"]:
            flags.append("ENP_CORE")
        if r["flag_shadow_vv"]:
            flags.append("SHADOW_VV")
        if r["flag_agri_disguise"]:
            flags.append("AGRI_DISGUISE")
        if r["flag_post_1994"]:
            flags.append("POST_1994")
        if r["flag_post_2017"]:
            flags.append("POST_2017")
        if r["ambiguous_multi_bld"]:
            flags.append("MULTI_BLD")
        media_tag = []
        if r["sv_jpg"]:
            media_tag.append(f"SV({r['sv_date']})")
        if r["place_photos"]:
            media_tag.append(f"Photos({len(r['place_photos'])})")
        yr_txt = f"{r['bld_year'] or '-'}"
        if r["newest_cluster_year"] and r["newest_cluster_year"] != r["bld_year"]:
            yr_txt += f" (max {r['newest_cluster_year']})"
        lines.append(
            f"| {r['rank']} | {r['enp_name']} | `{r['listing_status']}` | **{r['display_name']}** | {r['dist_enp_m']} m | "
            f"`{r['cla_zone'] or '-'}` | `{r['bld_refcat'] or '-'}` ({r['bld_dist_m']} m) | "
            f"`{r['bld_current_use'] or '-'}` / `{r['ovc_use'] or '-'}` | {yr_txt} | "
            f"{', '.join(flags) or '-'} | **{r['risk_score']}** | {', '.join(media_tag) or '-'} |"
        )

    lines.append("")
    lines.append("## Detailed Findings")
    for r in rows_sorted:
        lines.extend(
            [
                "",
                f"### #{r['rank']} — {r['display_name']} (`{r['listing_status']}` | Risk `{r['risk_score']}`)",
                f"- **ENP:** {r['enp_name']} (`{r['enp_code']}`, {r['enp_cat']}) | Dist: `{r['dist_enp_m']} m` | Coords: `{r['lat']}, {r['lon']}`",
                f"- **CLA Zoning:** `{r['cla_zone'] or '-'}` ({r['cla_plan'] or '-'}) | Municipality: {r['municipio'] or '-'}",
                f"- **Catastro Parcel:** `{r['parcel_refcat'] or '-'}` (`{r['parcel_match_type']}`, dist `{r['parcel_dist_m']} m`, area `{r['parcel_area_m2']} m2`)",
                f"- **Primary Building:** `{r['bld_refcat'] or '-'}` (dist `{r['bld_dist_m']} m`, use `{r['bld_current_use'] or '-'}`, year `{r['bld_year'] or '-'}`, footprint `{r['bld_area_m2']} m2`)",
                f"- **Nearby Buildings (<=35 m):** `{r['nearby_blds_35m'] or '-'}`",
                f"- **Catastro OVC:** `{r['ovc_use'] or '-'}` | built `{r['ovc_built_m2'] or '-'} m2` | addr `{r['ovc_address'] or '-'}` | `lcons`: `{r['ovc_lcons'] or '-'}`",
                f"- **Official VV Registry:** `{r['vv_id'] or 'NONE'}` | `{r['vv_name'] or '-'}` | `{r['vv_address'] or '-'}` | plazas `{r['vv_plazas'] or '-'}` | match dist `{r['vv_match_dist_m']}` m (sim `{r['vv_name_sim']}`)",
                f"- **Google Maps:** {r['google_maps_uri'] or '-'} | Website: {r['website_uri'] or '-'}",
                f"- **Forward Pipeline Check:** Stage 2 hits (`40 m`): `{r['stage2_hits_40m']}` (max `{r['stage2_max_m2']} m2`) | AgriPool hit: `{r['agripool_hit_40m']}` (`{r['agripool_max_m2']} m2`)",
                f"- **Media:** Street View `{r['sv_status']}` (`{r['sv_date']}`, `{r['sv_dist_m']} m`) -> `{r['sv_jpg'] or '-'}` | Places photos: `{len(r['place_photos'])}` | CEE Visual Check: **`{r['flag_unfinished_no_cee']}`**",
                f"- **Visual Review Note:** {r['visual_review_note'] or '-'}",
                f"- **Merged Google Maps Pins:** `{r['merged_places_count']}` | Alt pins: `{r['alt_pin_coords'] or '-'}`",
                f"- **Official Canarias CEE Registry:** `{'YES (' + str(r.get('cee_count', 0)) + ', #' + str(r.get('cee_reg_num', '')) + ', rating ' + str(r.get('cee_rating', '')) + ', ' + str(r.get('cee_fecha_registro', '')) + '..' + str(r.get('cee_fecha_vencimiento', '')) + ')' if r.get('has_official_cee') else 'NONE (0 CEEs registered)'}`",
                f"- **Links:** [IDECanarias]({r['idcan_url']}) | [Google Earth 3D]({r['ge3d_url']}) | [Catastro]({r['catastro_url']})",
            ]
        )

    md_path.write_text(_scrub_secret("\n".join(lines) + "\n", api_key), encoding="utf-8")

    if load_pg:
        load_to_postgis(MASTER_GPKG)

    return gpkg_path, json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Reversed ENP Vacation-Home Audit (VV/Places -> CLA + Catastro)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--enp", help='Target ENP name (e.g. "Barranco de Erques")')
    group.add_argument("--all-coastal-enps", action="store_true", help="Audit all ENPs intersecting the coastal corridor")
    parser.add_argument("--buffer-m", type=float, default=50.0, help="Perimeter buffer around ENP polygon in meters (default 50)")
    parser.add_argument("--search-radius-m", type=float, default=200.0, help="Places searchNearby circle radius in meters (default 200)")
    parser.add_argument("--skip-places", action="store_true", help="Use cached Places API results only (no live Places calls)")
    parser.add_argument("--skip-ovc", action="store_true", help="Use cached Catastro OVC results only")
    parser.add_argument("--skip-media", action="store_true", help="Skip downloading Street View & Places photos")
    parser.add_argument("--reuse-existing", action="store_true", help="Reuse already completed per-ENP JSON/GPKG outputs without repeating API/OVC/media work")
    parser.add_argument("--media-min-risk", type=int, default=45, help="Minimum risk score to auto-download Street View/Places photos (default 45)")
    parser.add_argument("--load-postgis", action="store_true", help="Load results to PostGIS tenerife_coast.enp_vacation_audit")
    args = parser.parse_args()

    api_key = _get_maps_key()
    if not api_key and not (args.skip_places and args.skip_media):
        raise RuntimeError("GOOGLE_MAPS_API_KEY is not set in environment or HKCU\\Environment.")

    enp_gdf = gpd.read_file(ENP_SHP).to_crs("EPSG:4083")
    enp_gdf = enp_gdf[enp_gdf["codigo"].astype(str).str.startswith("T-")].copy()

    if args.enp:
        q = strip_accents(args.enp).lower().strip()
        mask = enp_gdf["nombre"].astype(str).apply(lambda s: q in strip_accents(s).lower())
        target_enps = enp_gdf[mask].copy()
        if len(target_enps) == 0:
            raise RuntimeError(f"No Tenerife ENP matched '{args.enp}'.")
        out_slug = slugify(args.enp)
        run_label = ", ".join(target_enps["nombre"].astype(str).tolist())
    else:
        cz = gpd.read_file(STAGE0_GPKG, layer="coastal_zones_2500m").to_crs("EPSG:4083")
        cz_union = unary_union(cz.geometry)
        target_enps = enp_gdf[enp_gdf.geometry.intersects(cz_union)].copy()
        # Exclude inland mountain forest Corona Forestal (T-11, 0.0% coast)
        target_enps = target_enps[target_enps["codigo"].astype(str) != "T-11"].copy()
        # Clip Parque Rural de Teno (T-13) to our 12 coastal municipalities (Santiago del Teide sector)
        muni_gdf = gpd.read_file(MUNI_SHP).to_crs("EPSG:4083")
        codmuns_12 = {m["codmun"] for m in MUNICIPALITIES}
        cm_col = next(c for c in muni_gdf.columns if c.lower() in ("codmun", "codigo", "ine", "cod_mun"))
        muni_12_union = unary_union(muni_gdf[muni_gdf[cm_col].astype(str).str[:5].isin(codmuns_12)].geometry)
        t13_mask = target_enps["codigo"].astype(str) == "T-13"
        if t13_mask.any():
            target_enps.loc[t13_mask, "geometry"] = target_enps.loc[t13_mask, "geometry"].intersection(muni_12_union)
        target_enps = target_enps.sort_values("codigo")
        out_slug = "all_coastal_enps"
        run_label = f"All Coastal Corridor ENPs ({len(target_enps)})"

    vv_all = gpd.read_file(VV_GPKG, layer="vv_tenerife_all").to_crs("EPSG:4083")
    stage2_gdf = gpd.read_file(STAGE2_GPKG, layer="sam2_candidates_p90").to_crs("EPSG:4083") if STAGE2_GPKG.exists() else None
    agripool_gdf = gpd.read_file(AGRIPOOL_GPKG, layer="agri_with_pool_25m").to_crs("EPSG:4083") if AGRIPOOL_GPKG.exists() else None

    all_rows: List[Dict[str, Any]] = []
    all_circles: List[Dict[str, Any]] = []
    for _, erow in target_enps.iterrows():
        if args.reuse_existing:
            cached = load_cached_enp_result(str(erow["nombre"]))
            if cached is not None:
                rows, circles = cached
                all_rows.extend(rows)
                all_circles.extend(circles)
                continue
        rows, circles = audit_single_enp(
            enp_row=erow,
            vv_all=vv_all,
            stage2_gdf=stage2_gdf,
            agripool_gdf=agripool_gdf,
            api_key=api_key,
            buffer_m=args.buffer_m,
            search_radius_m=args.search_radius_m,
            skip_places=args.skip_places,
            skip_ovc=args.skip_ovc,
            skip_media=args.skip_media,
            sr_only_buffer=True,
            media_min_risk=args.media_min_risk,
        )
        all_rows.extend(rows)
        all_circles.extend(circles)

    gpkg_path, json_path, md_path = write_outputs(
        rows=all_rows,
        circle_rows=all_circles,
        out_slug=out_slug,
        run_label=run_label,
        api_key=api_key,
        load_pg=args.load_postgis,
    )
    print(f"\nSaved GPKG: {gpkg_path}")
    print(f"Saved JSON: {json_path}")
    print(f"Saved MD:   {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
