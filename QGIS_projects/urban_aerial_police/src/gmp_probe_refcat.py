"""Single-REFCAT Catastro OVC + Google Maps Platform Probe.

Queries for one cadastral reference (default: 38001A00400128):
  1. Spanish Catastro OVC Consulta_DNPRC (address, parcel m2, construction year, lcons units, lspr)
  2. Google Maps Places API (New) Nearby Search (200 m radius, minimal FieldMask)
  3. Google Maps Geocoding API Reverse Geocode (extra_computations=BUILDING_AND_ENTRANCES)
  4. Google Maps Street View Static API Metadata ($0 check; does not persist pano_id)
  5. Google Maps Solar API buildingInsights:findClosest

Never prints, logs, or stores MAPS_DEMO_KEY. Never auto-retries HTTP 400/403/429.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
from typing import Dict, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request
import winreg

import geopandas as gpd


SOLUTION_HEADER = "gmp_git_agentskills_v1"
USER_AGENT = "UrbanAerialPoliceTenerife/1.0"


def _get_maps_key() -> str:
    names = ("MAPS_API_KEY", "GOOGLE_MAPS_API_KEY", "MAPS_DEMO_KEY")
    for name in names:
        val = os.environ.get(name) or ""
        if val.strip():
            return val.strip()
    for root, subkey in (
        (winreg.HKEY_CURRENT_USER, r"Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(root, subkey) as k:
                for name in names:
                    try:
                        v, _ = winreg.QueryValueEx(k, name)
                        if v and str(v).strip():
                            return str(v).strip()
                    except FileNotFoundError:
                        continue
        except OSError:
            continue
    return ""


def _scrub_secret(text: str, secret: str) -> str:
    if secret and secret in text:
        return text.replace(secret, "[REDACTED]")
    return re.sub(r"(key=)[^&\"'\s]+", r"\1[REDACTED]", text)


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _http_json(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    body_obj: Optional[Dict] = None,
    secret: str = "",
) -> Tuple[int, Dict]:
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    data = json.dumps(body_obj).encode("utf-8") if body_obj is not None else None
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(_scrub_secret(raw, secret))
        except Exception:
            parsed = {"error_text": _scrub_secret(raw[:500], secret)}
        return exc.code, parsed
    except Exception as exc:
        return 0, {"error_text": _scrub_secret(str(exc), secret)}


def fetch_catastro_ovc(refcat: str) -> Dict:
    url = f"https://ovc.catastro.meh.es/OVCServWeb/OVCWcfCallejero/COVCCallejero.svc/json/Consulta_DNPRC?RefCat={urllib.parse.quote(refcat)}"
    status, data = _http_json(url)
    if status != 200:
        return {"http_status": status, "error": data}
    res = data.get("consulta_dnprcResult") or {}
    bico = res.get("bico") or {}
    if not bico and res.get("lrcdnp"):
        # Multi-unit urban/diseminado parcel: aggregate all sub-units from lrcdnp.rcdnp
        rcdnp = (res.get("lrcdnp") or {}).get("rcdnp") or []
        if isinstance(rcdnp, dict):
            rcdnp = [rcdnp]
        uses = []
        years = []
        total_sfc = 0
        addr_first = ""
        lcons_multi = []
        for item in rcdnp:
            debi_i = item.get("debi") or {}
            u_i = str(debi_i.get("luso") or "").strip()
            if u_i and u_i not in uses:
                uses.append(u_i)
            y_i = str(debi_i.get("ant") or "").strip()
            if y_i.isdigit():
                years.append(int(y_i))
            s_i = str(debi_i.get("sfc") or "").strip()
            if s_i.isdigit():
                total_sfc += int(s_i)
            dt_i = item.get("dt") or {}
            locs_i = dt_i.get("locs") or {}
            lourb_i = ((locs_i.get("lors") or {}).get("lorus") or {}).get("lourb") or locs_i.get("lous", {}).get("lourb") or {}
            dir_i = lourb_i.get("dir") or {}
            loint_i = lourb_i.get("loint") or {}
            if not addr_first and dir_i:
                addr_first = f"{dir_i.get('tv', '')} {dir_i.get('nv', '')} {dir_i.get('pnp', '')}{dir_i.get('plp', '')} ({dt_i.get('nm', '')})".strip()
            lcons_multi.append(
                {
                    "lcd": u_i.upper() or "UNIDAD",
                    "floor": loint_i.get("pt", ""),
                    "door": loint_i.get("pu", ""),
                    "area_m2": s_i,
                    "typology": f"Subunidad ({len(rcdnp)} en finca)",
                }
            )
        return {
            "http_status": status,
            "address": addr_first,
            "use": ", ".join(uses),
            "built_total_m2": str(total_sfc) if total_sfc else "",
            "construction_year": str(min(years)) if years else "",
            "parcel_area_m2": "",
            "parcel_type": f"Division horizontal ({len(rcdnp)} unidades)",
            "lcons": lcons_multi,
            "lspr": [],
        }
    bi = bico.get("bi") or {}
    debi = bi.get("debi") or {}
    finca = bico.get("finca") or {}
    lcons_raw = bico.get("lcons") or []
    if isinstance(lcons_raw, dict):
        lcons_raw = [lcons_raw]
    lcons = []
    for u in lcons_raw:
        loint = (((u.get("dt") or {}).get("lourb") or {}).get("loint") or {})
        lcons.append(
            {
                "lcd": u.get("lcd", ""),
                "floor": loint.get("pt", ""),
                "door": loint.get("pu", ""),
                "area_m2": (u.get("dfcons") or {}).get("stl", ""),
                "typology": (u.get("dvcons") or {}).get("dtip", ""),
            }
        )
    lspr_raw = bico.get("lspr") or []
    if isinstance(lspr_raw, dict):
        lspr_raw = [lspr_raw]
    lspr = [
        {
            "code": (s.get("dspr") or {}).get("ccc", ""),
            "desc": (s.get("dspr") or {}).get("dcc", ""),
            "area_m2": (s.get("dspr") or {}).get("ssp", ""),
        }
        for s in lspr_raw
    ]
    return {
        "http_status": status,
        "address": bi.get("ldt", ""),
        "use": debi.get("luso", ""),
        "built_total_m2": debi.get("sfc", ""),
        "construction_year": debi.get("ant", ""),
        "parcel_area_m2": ((finca.get("dff") or {}).get("ss", "")),
        "parcel_type": finca.get("ltp", ""),
        "lcons": lcons,
        "lspr": lspr,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Single-REFCAT Catastro OVC + Google Maps Platform probe.")
    parser.add_argument("--refcat", default="38001A00400128")
    parser.add_argument(
        "--corridor-dir",
        default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor",
    )
    args = parser.parse_args()

    refcat = args.refcat.strip().upper()
    cdir = Path(args.corridor_dir)
    key = _get_maps_key()
    if not key:
        raise RuntimeError("MAPS_DEMO_KEY is not set in process or User environment.")

    # Locate REFCAT in AgriPool or Stage 0 GPKG
    ap_gpkg = cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg"
    s0_gpkg = cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg"
    row = None
    src_layer = ""
    if ap_gpkg.exists():
        g = gpd.read_file(ap_gpkg, layer="agri_with_pool_25m")
        m = g[g["reference"].astype(str) == refcat]
        if len(m):
            row = m.iloc[0]
            src_layer = "agri_with_pool_25m"
    if row is None:
        g = gpd.read_file(s0_gpkg, layer="sr_buildings_flagged")
        m = g[g["reference"].astype(str) == refcat]
        if len(m) == 0:
            raise RuntimeError(f"REFCAT {refcat} not found in AgriPool or Stage 0 GPKG.")
        row = m.iloc[0]
        src_layer = "sr_buildings_flagged"

    cent_wgs = gpd.GeoSeries([row.geometry.centroid], crs="EPSG:4083").to_crs("EPSG:4326").iloc[0]
    lat, lon = float(cent_wgs.y), float(cent_wgs.x)
    print(f"=== Single-REFCAT Probe: {refcat} ({src_layer}) ===")
    print(f"  Centroid WGS84: lat={lat:.6f}, lon={lon:.6f}")

    # 1. Catastro OVC
    ovc = fetch_catastro_ovc(refcat)
    print(f"  [Catastro OVC] HTTP {ovc['http_status']} | use={ovc.get('use')} | year={ovc.get('construction_year')} | built={ovc.get('built_total_m2')} m2 | units={len(ovc.get('lcons', []))}")

    # 2. Places API (New) Nearby Search (NO retries on 400/403/429)
    places_url = "https://places.googleapis.com/v1/places:searchNearby"
    places_headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": "places.id,places.displayName,places.primaryType,places.types,places.formattedAddress,places.businessStatus,places.googleMapsUri,places.location",
        "X-Goog-Maps-Solution-ID": SOLUTION_HEADER,
    }
    places_body = {
        "maxResultCount": 10,
        "locationRestriction": {
            "circle": {
                "center": {"latitude": lat, "longitude": lon},
                "radius": 200.0,
            }
        },
    }
    p_status, p_data = _http_json(places_url, method="POST", headers=places_headers, body_obj=places_body, secret=key)
    places_parsed = []
    if p_status == 200:
        for pl in p_data.get("places") or []:
            loc = pl.get("location") or {}
            plat, plon = loc.get("latitude"), loc.get("longitude")
            dist_m = round(_haversine_m(lat, lon, plat, plon), 1) if (plat is not None and plon is not None) else None
            places_parsed.append(
                {
                    "name": (pl.get("displayName") or {}).get("text", ""),
                    "primary_type": pl.get("primaryType", ""),
                    "types": pl.get("types", []),
                    "business_status": pl.get("businessStatus", ""),
                    "address": pl.get("formattedAddress", ""),
                    "dist_m": dist_m,
                    "google_maps_uri": pl.get("googleMapsUri", ""),
                }
            )
        places_parsed.sort(key=lambda x: x["dist_m"] if x["dist_m"] is not None else 99999)
    print(f"  [Places API (New)] HTTP {p_status} | count={len(places_parsed)}")

    # 3. Geocoding API Reverse Geocode (with BUILDING_AND_ENTRANCES)
    geo_url = (
        f"https://maps.googleapis.com/maps/api/geocode/json?"
        f"latlng={lat:.6f},{lon:.6f}&extra_computations=BUILDING_AND_ENTRANCES&key={urllib.parse.quote(key)}"
    )
    g_status, g_data = _http_json(geo_url, headers={"X-Goog-Maps-Solution-ID": SOLUTION_HEADER}, secret=key)
    geo_summary = {
        "http_status": g_status,
        "api_status": g_data.get("status", g_data.get("error_message", "")),
        "error_message": _scrub_secret(str(g_data.get("error_message", "")), key),
        "top_result": {},
        "buildings_count": len(g_data.get("buildings") or []),
        "entrances_count": len(g_data.get("entrances") or []),
    }
    if g_status == 200 and (g_data.get("results") or []):
        r0 = g_data["results"][0]
        geo_summary["top_result"] = {
            "formatted_address": r0.get("formatted_address", ""),
            "location_type": ((r0.get("geometry") or {}).get("location_type", "")),
            "types": r0.get("types", []),
            "place_id": r0.get("place_id", ""),
        }
    print(f"  [Geocoding API] HTTP {g_status} | status={geo_summary['api_status']} | buildings={geo_summary['buildings_count']} | entrances={geo_summary['entrances_count']}")

    # 4. Street View Static API Metadata ($0; do not persist pano_id long-term)
    sv_url = (
        f"https://maps.googleapis.com/maps/api/streetview/metadata?"
        f"location={lat:.6f},{lon:.6f}&radius=150&key={urllib.parse.quote(key)}"
    )
    sv_status, sv_data = _http_json(sv_url, headers={"X-Goog-Maps-Solution-ID": SOLUTION_HEADER}, secret=key)
    sv_dist = None
    if sv_data.get("location"):
        sv_dist = round(
            _haversine_m(lat, lon, float(sv_data["location"]["lat"]), float(sv_data["location"]["lng"])),
            1,
        )
    sv_summary = {
        "http_status": sv_status,
        "api_status": sv_data.get("status", ""),
        "date": sv_data.get("date", ""),
        "copyright": sv_data.get("copyright", ""),
        "distance_m": sv_dist,
        "error_message": _scrub_secret(str(sv_data.get("error_message", "")), key),
    }
    print(f"  [Street View Metadata] HTTP {sv_status} | status={sv_summary['api_status']} | date={sv_summary['date']} | dist={sv_dist}")

    # 5. Solar API buildingInsights:findClosest
    sol_url = (
        f"https://solar.googleapis.com/v1/buildingInsights:findClosest?"
        f"location.latitude={lat:.6f}&location.longitude={lon:.6f}&requiredQuality=MEDIUM&key={urllib.parse.quote(key)}"
    )
    s_status, s_data = _http_json(sol_url, headers={"X-Goog-Maps-Solution-ID": SOLUTION_HEADER}, secret=key)
    sol_summary = {"http_status": s_status}
    if s_status == 200:
        sp = s_data.get("solarPotential") or {}
        wr = sp.get("wholeRoofStats") or {}
        segs = sp.get("roofSegmentStats") or []
        sol_summary.update(
            {
                "imagery_date": s_data.get("imageryDate", {}),
                "imagery_quality": s_data.get("imageryQuality", ""),
                "whole_roof_area_m2": wr.get("areaMeters2"),
                "max_array_panels": sp.get("maxArrayPanelsCount"),
                "max_sunshine_hours_yr": sp.get("maxSunshineHoursPerYear"),
                "roof_segments_count": len(segs),
                "segment_pitches_deg": [round(float(sg.get("pitchDegrees", 0)), 1) for sg in segs[:8]],
            }
        )
    else:
        err = s_data.get("error") or s_data
        sol_summary["error"] = _scrub_secret(json.dumps(err, ensure_ascii=False)[:400], key)
    print(f"  [Solar API] HTTP {s_status} | keys={list(sol_summary.keys())}")

    out_obj = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "refcat": refcat,
        "source_layer": src_layer,
        "local_gis": {
            "municipio": str(row.get("municipio") or ""),
            "zone": str(row.get("ETIQUETA") or ""),
            "enp_name": str(row.get("enp_name") or ""),
            "enp_cat": str(row.get("enp_cat") or ""),
            "currentUse": str(row.get("currentUse") or ""),
            "footprint_area_m2": float(row.get("area_m2") or 0.0),
            "max_pool_m2": float(row.get("max_pool_m2") or 0.0) if "max_pool_m2" in row.index else None,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
        },
        "catastro_ovc": ovc,
        "gmp_places_nearby": {
            "http_status": p_status,
            "places": places_parsed,
            "raw_error": _scrub_secret(json.dumps(p_data.get("error", p_data), ensure_ascii=False)[:400], key) if p_status != 200 else "",
        },
        "gmp_geocoding": geo_summary,
        "gmp_streetview_metadata": sv_summary,
        "gmp_solar": sol_summary,
    }

    json_path = cdir / f"gmp_probe_{refcat}.json"
    json_path.write_text(_scrub_secret(json.dumps(out_obj, ensure_ascii=False, indent=2), key), encoding="utf-8")

    # Build concise Markdown dossier
    lines = [
        f"# REFCAT Dossier: `{refcat}` (Catastro OVC + Google Maps Platform Probe)",
        "",
        f"Generated: `{out_obj['generated_utc']}` | Location: `{lat:.6f}, {lon:.6f}` | ENP: **{out_obj['local_gis']['enp_name'] or '-'}** (`{out_obj['local_gis']['zone']}`)",
        "",
        "## 1. Catastro OVC (`Consulta_DNPRC`)",
        f"- **Address:** {ovc.get('address', '-')}",
        f"- **Declared dominant use:** **`{ovc.get('use', '-')}`** | **Construction year:** **`{ovc.get('construction_year', '-')}`** | **Official built:** **`{ovc.get('built_total_m2', '-')} m2`** | **Parcel area:** `{ovc.get('parcel_area_m2', '-')} m2`",
        f"- **Our HSV pool scan:** **`{out_obj['local_gis']['max_pool_m2']} m2`**",
        "",
        "| Unit (`lcd`) | Floor (`pt`) | Door | Area (m2) | Typology (`dtip`) |",
        "| :--- | :--- | :--- | ---: | :--- |",
    ]
    for u in ovc.get("lcons", []):
        lines.append(f"| `{u['lcd']}` | `{u['floor']}` | `{u['door']}` | {u['area_m2']} | {u['typology']} |")

    lines.extend([
        "",
        "## 2. Google Maps Platform Probe (`MAPS_DEMO_KEY`, single REFCAT)",
        "",
        f"### A. Places API (New) `searchNearby` (200 m radius) — HTTP `{p_status}`",
    ])
    if p_status == 200 and places_parsed:
        lines.append("")
        lines.append("| Place Name | Primary Type | Status | Dist (m) | Address |")
        lines.append("| :--- | :--- | :--- | ---: | :--- |")
        for pl in places_parsed:
            lines.append(f"| {pl['name']} | `{pl['primary_type']}` | `{pl['business_status']}` | {pl['dist_m']} | {pl['address']} |")
    elif p_status == 200:
        lines.append("- No places found within 200 m.")
    else:
        lines.append(f"- Error: `{out_obj['gmp_places_nearby']['raw_error']}`")

    lines.extend([
        "",
        f"### B. Geocoding API (Reverse + `BUILDING_AND_ENTRANCES`) — HTTP `{g_status}` (`{geo_summary['api_status']}`)",
    ])
    if geo_summary["top_result"]:
        tr = geo_summary["top_result"]
        lines.append(f"- **Formatted address:** {tr['formatted_address']} (`{tr['location_type']}`)")
        lines.append(f"- **Buildings outlines returned:** `{geo_summary['buildings_count']}` | **Entrances returned:** `{geo_summary['entrances_count']}`")
    else:
        lines.append(f"- Detail: `{geo_summary['error_message'] or 'no results'}`")

    lines.extend([
        "",
        f"### C. Street View Static API Metadata (`$0`) — HTTP `{sv_status}` (`{sv_summary['api_status']}`)",
        f"- **Date:** `{sv_summary['date'] or '-'}` | **Distance:** `{sv_dist if sv_dist is not None else '-'} m` | **Note:** {sv_summary['copyright'] or sv_summary['error_message'] or '-'}",
        "",
        f"### D. Solar API `buildingInsights:findClosest` — HTTP `{s_status}`",
    ])
    if s_status == 200:
        lines.append(
            f"- **Imagery:** `{sol_summary.get('imagery_date')}` (`{sol_summary.get('imagery_quality')}`) | "
            f"**Whole roof:** `{sol_summary.get('whole_roof_area_m2')} m2` | **Segments:** `{sol_summary.get('roof_segments_count')}` | "
            f"**Pitches:** `{sol_summary.get('segment_pitches_deg')}` | **Max panels:** `{sol_summary.get('max_array_panels')}`"
        )
    else:
        lines.append(f"- Response: `{sol_summary.get('error', '')}`")

    md_path = cdir / f"GMP_Probe_{refcat}.md"
    md_path.write_text(_scrub_secret("\n".join(lines) + "\n", key), encoding="utf-8")
    print(f"Saved JSON: {json_path}")
    print(f"Saved Dossier: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
