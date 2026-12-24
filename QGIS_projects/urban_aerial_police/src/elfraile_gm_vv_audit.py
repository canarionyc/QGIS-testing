"""El Fraile (Arona) SRPA-1 Google Maps Places (New) Lodging Sweep + Official VV & RCEE Audit.

Uses strictly minimal FieldMask, sends X-Goog-Maps-Solution-ID: gmp_git_agentskills_v1,
never prints or logs API keys, and never auto-retries HTTP 400/403/429.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import urllib.error
import urllib.request
import winreg

import geopandas as gpd
from shapely.geometry import Point

PROJECT_ROOT = Path(r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police")
COASTAL_DIR = PROJECT_ROOT / "coastal_corridor"
OUT_JSON = COASTAL_DIR / "elfraile_gm_vv_audit.json"
OUT_MD = COASTAL_DIR / "elfraile_gm_vv_audit.md"
RCEE_IDX = COASTAL_DIR / "enp_vv_audit" / "open_data" / "rcee_tenerife_index.csv"

SOLUTION_HEADER = "gmp_git_agentskills_v1"
FIELD_MASK = "places.id,places.displayName,places.location,places.websiteUri,places.googleMapsUri,places.primaryType"


def _get_api_key() -> str:
    for name in ("GOOGLE_MAPS_API_KEY", "MAPS_API_KEY"):
        v = (os.environ.get(name) or "").strip()
        if v:
            return v
    for root, subkey in (
        (winreg.HKEY_CURRENT_USER, r"Environment"),
        (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
    ):
        try:
            with winreg.OpenKey(root, subkey) as k:
                for name in ("GOOGLE_MAPS_API_KEY", "MAPS_API_KEY"):
                    try:
                        v, _ = winreg.QueryValueEx(k, name)
                        if v and str(v).strip():
                            return str(v).strip()
                    except FileNotFoundError:
                        continue
        except OSError:
            continue
    return ""


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(math.sqrt(a))


def load_rcee_index() -> dict[str, list[dict]]:
    idx: dict[str, list[dict]] = {}
    if not RCEE_IDX.exists():
        return idx
    with RCEE_IDX.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        rc_col = next((c for c in cols if "ref" in c.lower() or "rc" in c.lower()), cols[0])
        for row in reader:
            rc_raw = (row.get(rc_col) or "").strip().upper()
            if len(rc_raw) >= 14:
                rc14 = rc_raw[:14]
                idx.setdefault(rc14, []).append(row)
    return idx


def search_nearby_lodging(api_key: str, lat: float, lon: float, radius_m: float = 480.0) -> tuple[int, list[dict]]:
    url = "https://places.googleapis.com/v1/places:searchNearby"
    body = {
        "includedTypes": ["lodging"],
        "maxResultCount": 20,
        "locationRestriction": {
            "circle": {
                "center": {"latitude": lat, "longitude": lon},
                "radius": radius_m,
            }
        },
    }
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": FIELD_MASK,
        "X-Goog-Maps-Solution-ID": SOLUTION_HEADER,
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
            return resp.status, data.get("places", [])
    except urllib.error.HTTPError as exc:
        # Never auto-retry 400/403/429
        return exc.code, []


def main() -> int:
    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError("Missing GOOGLE_MAPS_API_KEY in environment/registry")

    # 6 circles (radius 480 m) tiling El Fraile SRPA-1 AOI (28.017-28.031 N, -16.670 to -16.646 W)
    circles = [
        ("NW_CampingNauta", 28.0285, -16.6635),
        ("NC_NorthSRPA",    28.0285, -16.6555),
        ("NE_GuargachoEdge",28.0285, -16.6485),
        ("SW_EstrellaSur",  28.0218, -16.6655),
        ("SC_ElFraileEdge", 28.0218, -16.6565),
        ("SE_Toscasur",     28.0218, -16.6490),
    ]

    places_by_id: dict[str, dict] = {}
    statuses = []
    for cname, lat, lon in circles:
        st, plist = search_nearby_lodging(api_key, lat, lon, 480.0)
        statuses.append({"circle": cname, "lat": lat, "lon": lon, "http_status": st, "count": len(plist)})
        print(f"Circle {cname}: HTTP {st} -> {len(plist)} lodging places")
        if st in (400, 403, 429):
            raise RuntimeError(f"Stopped immediately on HTTP {st} (no auto-retry)")
        for pl in plist:
            pid = pl.get("id")
            if pid and pid not in places_by_id:
                places_by_id[pid] = pl

    # Load spatial reference layers in EPSG:4083
    parcels = gpd.read_file(PROJECT_ROOT / "Stage0_Arona_Rural_Audit.gpkg", layer="fraile_aoi_parcels").to_crs("EPSG:4083")
    cla_sr = gpd.read_file(COASTAL_DIR / "SouthTenerife_Coast_Stage0_Audit.gpkg", layer="cla_coastal_sr").to_crs("EPSG:4083")
    vv_all = gpd.read_file(COASTAL_DIR / "Canarias_VV_Tenerife.gpkg", layer="vv_tenerife_all").to_crs("EPSG:4083")
    s3 = gpd.read_file(PROJECT_ROOT / "Stage3_VLM_Verified.gpkg", layer="vlm_gemini_v3_3cls_fs_strict_p90").to_crs("EPSG:4083")
    rcee_idx = load_rcee_index()

    minx, miny, maxx, maxy = s3.total_bounds
    vv_ef = vv_all.cx[minx - 150:maxx + 150, miny - 150:maxy + 150].copy()
    vv_ef_wgs = vv_ef.to_crs("EPSG:4326")

    # Classify each Google Maps place
    gm_rows = []
    for pid, pl in places_by_id.items():
        loc = pl.get("location") or {}
        lat, lon = loc.get("latitude"), loc.get("longitude")
        if lat is None or lon is None:
            continue
        pt_wgs = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326")
        pt_utm = pt_wgs.to_crs("EPSG:4083").iloc[0]

        # Check CLA SR*
        sr_hits = cla_sr[cla_sr.contains(pt_utm)]
        sr_zone = str(sr_hits.iloc[0]["ETIQUETA"]) if len(sr_hits) else "SUC/NO_SR"

        # Exact parcel containment (or nearest within 20 m)
        p_hits = parcels[parcels.contains(pt_utm)]
        if len(p_hits):
            refcat = str(p_hits.iloc[0]["nationalCadastralReference"])
            parcel_dist = 0.0
        else:
            dists = parcels.geometry.distance(pt_utm)
            idx_min = dists.idxmin()
            parcel_dist = float(dists.loc[idx_min])
            refcat = str(parcels.loc[idx_min, "nationalCadastralReference"]) if parcel_dist <= 25.0 else ""

        # Nearest official VV
        best_vv_dist = 99999.0
        best_vv_id = ""
        best_vv_name = ""
        for _, vr in vv_ef_wgs.iterrows():
            d = _haversine_m(lat, lon, vr.geometry.y, vr.geometry.x)
            if d < best_vv_dist:
                best_vv_dist = d
                best_vv_id = str(vr.get("id", ""))
                best_vv_name = str(vr.get("nombre", ""))

        # CEE check
        cees = rcee_idx.get(refcat[:14].upper(), []) if refcat else []

        gm_rows.append(
            {
                "place_id": pid,
                "name": (pl.get("displayName") or {}).get("text", ""),
                "primary_type": pl.get("primaryType", ""),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "sr_zone": sr_zone,
                "in_sr": sr_zone != "SUC/NO_SR",
                "refcat": refcat,
                "parcel_dist_m": round(parcel_dist, 1),
                "nearest_vv_m": round(best_vv_dist, 1) if best_vv_dist < 99999 else None,
                "nearest_vv_id": best_vv_id if best_vv_dist <= 110 else "",
                "nearest_vv_name": best_vv_name if best_vv_dist <= 110 else "",
                "cee_count": len(cees),
                "website": pl.get("websiteUri", ""),
                "gmaps_uri": pl.get("googleMapsUri", ""),
            }
        )

    gm_rows.sort(key=lambda r: (not r["in_sr"], r["nearest_vv_id"] != "", r["name"]))

    # Also summarize the 16 official VVs in El Fraile SRPA-1 with RCEE lookup
    vv_ef_strict = vv_all.cx[minx:maxx, miny:maxy].copy()
    vv_sr = gpd.sjoin(vv_ef_strict, cla_sr[["ETIQUETA", "geometry"]], predicate="within", how="inner").drop(columns=["index_right"])
    vv_sr = gpd.sjoin(vv_sr, parcels[["nationalCadastralReference", "geometry"]], predicate="within", how="left")
    vv_sr_rows = []
    for _, vr in vv_sr.iterrows():
        rc = str(vr.get("nationalCadastralReference") or "")
        cees = rcee_idx.get(rc[:14].upper(), []) if rc and rc != "nan" else []
        vv_sr_rows.append(
            {
                "refcat": rc if rc != "nan" else "",
                "vv_id": str(vr.get("id", "")),
                "nombre": str(vr.get("nombre", "")),
                "plazas": int(vr.get("plazas") or 0),
                "sr_zone": str(vr.get("ETIQUETA", "")),
                "direccion": str(vr.get("direccion", "")),
                "cee_count": len(cees),
            }
        )

    # Check key El Fraile showcase REFCATs in RCEE
    key_rcs = ["002200800CS30B", "38006A00400280", "38006A00400359", "38006A00400358", "38006A00400356", "38006A00400384", "38006A00400306"]
    key_cee = {rc: len(rcee_idx.get(rc[:14].upper(), [])) for rc in key_rcs}

    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "circles": statuses,
        "total_gm_unique": len(gm_rows),
        "gm_in_sr": sum(1 for r in gm_rows if r["in_sr"]),
        "gm_in_sr_no_vv_110m": sum(1 for r in gm_rows if r["in_sr"] and not r["nearest_vv_id"]),
        "gm_places": gm_rows,
        "vv_in_sr_count": len(vv_sr_rows),
        "vv_in_sr": vv_sr_rows,
        "key_refcat_cee": key_cee,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write compact Markdown summary
    lines = [
        "# El Fraile (Arona) — Auditoría VV + Google Maps Places + RCEE",
        "",
        f"- Círculos Places API (New): **{len(circles)}** (`480 m`) | Lugares únicos `lodging`: **{len(gm_rows)}**",
        f"- En Suelo Rústico (`SR*`): **{payload['gm_in_sr']}** (de los cuales sin VV en `110 m`: **{payload['gm_in_sr_no_vv_110m']}**)",
        f"- Viviendas Vacacionales oficiales en `SRPA-1` (El Fraile AOI): **{len(vv_sr_rows)}**",
        "",
        "## Google Maps `lodging` en Suelo Rústico (`SR*`)",
        "",
        "| REFCAT | Nombre | Tipo | Suelo | VV <= 110 m | CEE | Web |",
        "| :--- | :--- | :--- | :--- | :--- |---:|:---|",
    ]
    for r in gm_rows:
        if r["in_sr"]:
            vv_txt = f"{r['nearest_vv_id']} ({r['nearest_vv_m']} m)" if r["nearest_vv_id"] else f"NO (min {r['nearest_vv_m']} m)"
            lines.append(f"| `{r['refcat'] or 'SIN_REFCAT'}` | {r['name']} | `{r['primary_type']}` | `{r['sr_zone']}` | {vv_txt} | {r['cee_count']} | {r['website'][:45]} |")
    lines += [
        "",
        "## VV Oficiales en `SRPA-1` (El Fraile AOI)",
        "",
        "| REFCAT | Registro VV | Nombre | Plazas | CEE | Dirección |",
        "| :--- | :--- | :--- |---:|---:|:---|",
    ]
    for r in vv_sr_rows:
        lines.append(f"| `{r['refcat']}` | `{r['vv_id']}` | {r['nombre']} | {r['plazas']} | {r['cee_count']} | {r['direccion']} |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n=== SUMMARY ===")
    print(f"Total GM lodging: {len(gm_rows)} | In SR*: {payload['gm_in_sr']} | In SR* no VV<=110m: {payload['gm_in_sr_no_vv_110m']}")
    print("Key REFCAT CEE counts:", key_cee)
    print("\nGM lodging in SR*:")
    for r in gm_rows:
        if r["in_sr"]:
            print(f"  {r['refcat'] or 'NO_RC':16s} | {r['sr_zone']:7s} | {r['name'][:38]:38s} | type={r['primary_type']:16s} | VV={r['nearest_vv_id'] or 'NONE'} ({r['nearest_vv_m']}m) | CEE={r['cee_count']}")
    print("\nOfficial VVs in SRPA-1 with CEE:")
    for r in vv_sr_rows:
        print(f"  {r['refcat']:16s} | {r['vv_id']:16s} | {r['nombre'][:28]:28s} | pl={r['plazas']:2d} | CEE={r['cee_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
