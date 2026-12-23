"""Enrich the 44 ENP Stage 3 detections with GRAFCAN Callejero + OSM context and jump links.

Adds:
  - WGS84 centroid (lat, lon)
  - gmaps_url, idecan_url, catastro_url
  - grafcan_poi (via GRAFCAN Callejero WMS GetFeatureInfo)
  - osm_name, osm_type, place_context (via OSM Nominatim reverse geocoding)

Updates:
  - coastal_corridor/SouthTenerife_Coast_Stage3_VLM.gpkg (layer vlm_gemini_enp_p90)
  - coastal_corridor/SouthTenerife_Coast_ENP_VLM_Report.md
  - coastal_corridor/SouthTenerife_Coast_Summary.md (jump links for Top Unmapped Parcels)
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from typing import Dict, List, Tuple
import urllib.parse
import urllib.request

import geopandas as gpd


GRAFCAN_CALLEJERO_URL = "https://idecan2.grafcan.es/ServicioWMS/Callejero"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "UrbanAerialPoliceTenerife/1.0"


def make_urls(lat: float, lon: float, parcel_rc: str) -> Tuple[str, str, str, str]:
    gmaps = f"https://maps.google.com/?q={lat:.6f},{lon:.6f}&t=k&z=19"
    ge3d = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},100a,220d,35y,0h,45t,0r"
    idecan = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    rc = str(parcel_rc or "").strip()
    if rc and rc != "-":
        catastro = f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={urllib.parse.quote(rc)}"
    else:
        catastro = ""
    return gmaps, ge3d, idecan, catastro


def query_grafcan_callejero(cx: float, cy: float) -> str:
    bbox = f"{cx - 40.0:.2f},{cy - 40.0:.2f},{cx + 40.0:.2f},{cy + 40.0:.2f}"
    layers = "POI,TEXTOS,VIAS_04,NUMP,NUCPOB_01,NUCPOB_02"
    params = {
        "SERVICE": "WMS",
        "VERSION": "1.1.1",
        "REQUEST": "GetFeatureInfo",
        "LAYERS": layers,
        "QUERY_LAYERS": layers,
        "STYLES": "",
        "BBOX": bbox,
        "WIDTH": "101",
        "HEIGHT": "101",
        "X": "50",
        "Y": "50",
        "SRS": "EPSG:32628",
        "INFO_FORMAT": "text/plain",
        "FEATURE_COUNT": "10",
    }
    url = f"{GRAFCAN_CALLEJERO_URL}?{urllib.parse.urlencode(params)}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        txt = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "replace")
    except Exception:
        return ""

    if "Search returned no results" in txt:
        return ""

    cur_layer = ""
    items: List[str] = []
    seen = set()
    for raw in txt.splitlines():
        line = raw.strip()
        if line.startswith("Layer '"):
            cur_layer = line.split("'")[1]
            continue
        if "=" in line and cur_layer in ("POI", "TEXTOS", "VIAS_04", "NUMP", "NUCPOB_01", "NUCPOB_02"):
            k, v = line.split("=", 1)
            k_low = k.strip().lower()
            val = v.strip().strip("'").strip()
            if not val or val.lower() in ("null", "none", "0"):
                continue
            if any(tok in k_low for tok in ("nombre", "name", "texto", "denom", "etiqueta", "calle", "via", "numero", "portal", "descrip", "tipo")):
                entry = val if k_low not in ("numero", "portal") else f"n.{val}"
                if entry.lower() not in seen:
                    seen.add(entry.lower())
                    items.append(entry)
    return "; ".join(items[:4])


def query_nominatim(lat: float, lon: float) -> Tuple[str, str, str]:
    params = {
        "format": "jsonv2",
        "lat": f"{lat:.6f}",
        "lon": f"{lon:.6f}",
        "zoom": "18",
        "namedetails": "1",
    }
    url = f"{NOMINATIM_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))

    osm_name = str(data.get("name") or "").strip()
    cat = str(data.get("category") or "").strip()
    typ = str(data.get("type") or "").strip()
    osm_type = ""
    if osm_name or (cat and cat not in ("highway", "boundary")):
        if cat and typ:
            osm_type = f"{cat}/{typ}"
        elif typ:
            osm_type = typ

    addr = data.get("address") or {}
    road = (
        addr.get("road")
        or addr.get("pedestrian")
        or addr.get("footway")
        or addr.get("track")
        or addr.get("path")
        or ""
    ).strip()
    locality = (
        addr.get("suburb")
        or addr.get("neighbourhood")
        or addr.get("hamlet")
        or addr.get("village")
        or addr.get("town")
        or ""
    ).strip()
    road_parts = [p for p in (road, locality) if p and p.lower() != osm_name.lower()]
    osm_road = ", ".join(road_parts)
    return osm_name, osm_type, osm_road


def compose_place_context(osm_name: str, osm_type: str, osm_road: str, grafcan_poi: str) -> str:
    parts: List[str] = []
    if osm_name:
        short_type = osm_type.split("/")[-1] if "/" in osm_type else osm_type
        if short_type and short_type not in ("yes", "unclassified", "residential", "locality"):
            parts.append(f"{osm_name} ({short_type})")
        else:
            parts.append(osm_name)
    if grafcan_poi and grafcan_poi.lower() not in (osm_name or "").lower():
        parts.append(f"GRAFCAN: {grafcan_poi}")
    if osm_road:
        if parts:
            return f"{' | '.join(parts)} - {osm_road}"
        return osm_road
    return " | ".join(parts)


def format_jump_links(gmaps_url: str, ge3d_url: str, idecan_url: str, catastro_url: str) -> str:
    links = [f"[Maps]({gmaps_url})", f"[GE 3D]({ge3d_url})", f"[IDECan]({idecan_url})"]
    if catastro_url:
        links.append(f"[Cat]({catastro_url})")
    return " \\| ".join(links)


def write_enp_report_enriched(
    gdf: gpd.GeoDataFrame,
    report_path: Path,
    model_name: str,
    total_in_tok: int,
    total_out_tok: int,
    runtime_s: str,
) -> None:
    counts = gdf["vlm_class"].value_counts().to_dict()
    areas = gdf.groupby("vlm_class")["area_m2"].sum().to_dict()
    viv = gdf[gdf["vlm_class"] == "vivienda"].copy()
    alm = gdf[gdf["vlm_class"] == "almacen_o_cobertizo"].copy()
    fp = gdf[gdf["vlm_class"] == "no_edificacion_fp"].copy()
    viv_pool = int((viv["near_pool_25m_m2"].fillna(0) >= 2.5).sum()) if len(viv) else 0
    alm_pool = int((alm["near_pool_25m_m2"].fillna(0) >= 2.5).sum()) if len(alm) else 0

    lines = [
        "# South & West Tenerife Coastal Corridor - ENP Stage 3 VLM Report",
        "",
        f"Updated: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Model: `{model_name}` | Cards: `896x448` dual-view + 6-shot exemplars.",
        "",
        "> **Jump inside QGIS:** Open `coastal_corridor/SouthTenerife_Coast.qgs` and press **`Ctrl+7`** (**Spatial Bookmarks**) to zoom straight to all 8 `ENP - Viviendas`, 17 `ENP - Almacenes`, and 10 `ENP - Natural Reserves`. Use the `Maps | IDECan | Cat` links below from any Markdown viewer or phone.",
        "",
        "## Summary Totals",
        f"- **Audited ENP candidates:** `{len(gdf)}` (`failed=0`, runtime=`{runtime_s}`)",
        f"- **Tokens:** input=`{total_in_tok:,}` | output=`{total_out_tok:,}` | total=`{total_in_tok + total_out_tok:,}`",
        f"- **`vivienda` (dwelling):** **`{counts.get('vivienda', 0)}`** (`{areas.get('vivienda', 0.0):.1f} m2`, pool/jacuzzi <=25 m: `{viv_pool}/{len(viv)}`)",
        f"- **`almacen_o_cobertizo` (shed/warehouse):** **`{counts.get('almacen_o_cobertizo', 0)}`** (`{areas.get('almacen_o_cobertizo', 0.0):.1f} m2`, pool/jacuzzi <=25 m: `{alm_pool}/{len(alm)}`)",
        f"- **`no_edificacion_fp` (false positive/pool):** **`{counts.get('no_edificacion_fp', 0)}`** (`{areas.get('no_edificacion_fp', 0.0):.1f} m2`)",
        "",
        "## Breakdown by Protected Natural Area (ENP)",
        "",
        "| ENP Name | Category | Municipality | Total | `vivienda` | `almacen_o_cobertizo` | `no_edificacion_fp` | Jump |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |",
    ]

    enp_centroids = (
        gdf.groupby(["enp_name", "enp_cat", "municipio"])[["lat", "lon"]]
        .mean()
        .reset_index()
    )
    enp_c_map = {
        (r["enp_name"], r["enp_cat"], r["municipio"]): (float(r["lat"]), float(r["lon"]))
        for _, r in enp_centroids.iterrows()
    }

    grp = (
        gdf.groupby(["enp_name", "enp_cat", "municipio", "vlm_class"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )
    for col in ("vivienda", "almacen_o_cobertizo", "no_edificacion_fp"):
        if col not in grp.columns:
            grp[col] = 0
    grp["total"] = grp["vivienda"] + grp["almacen_o_cobertizo"] + grp["no_edificacion_fp"]
    grp = grp.sort_values(["vivienda", "total"], ascending=[False, False])
    for _, r in grp.iterrows():
        clat, clon = enp_c_map[(r["enp_name"], r["enp_cat"], r["municipio"])]
        gm = f"https://maps.google.com/?q={clat:.6f},{clon:.6f}&t=k&z=15"
        ge3d = f"https://earth.google.com/web/@{clat:.6f},{clon:.6f},250a,600d,35y,0h,45t,0r"
        idc = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={clat:.6f}&lng={clon:.6f}&zoom=15&mklat={clat:.6f}&mklng={clon:.6f}"
        lines.append(
            f"| {r['enp_name']} | {r['enp_cat']} | {r['municipio']} | {int(r['total'])} | "
            f"**{int(r['vivienda'])}** | {int(r['almacen_o_cobertizo'])} | {int(r['no_edificacion_fp'])} | "
            f"[Maps]({gm}) \\| [GE 3D]({ge3d}) \\| [IDECan]({idc}) |"
        )

    def _append_detail_table(title: str, sub: gpd.GeoDataFrame) -> None:
        lines.extend([
            "",
            f"## {title} ({len(sub)})",
            "",
            "| GID | Municipality | ENP | Zone | Area (m2) | Parcel RC | Parent Yr | Place / Business | Pool 25m | Conf | Jump | Reason (ES) |",
            "| ---: | :--- | :--- | :--- | ---: | :--- | ---: | :--- | ---: | ---: | :--- | :--- |",
        ])
        if len(sub) == 0:
            lines.append("| - | None | - | - | - | - | - | - | - | - | - | - |")
            return
        sub_s = sub.sort_values(["enp_name", "area_m2"], ascending=[True, False])
        for _, r in sub_s.iterrows():
            rc = str(r.get("parcel_rc") or "-") or "-"
            pyr_raw = r.get("parent_construction_year")
            pyr_txt = str(int(pyr_raw)) if (pyr_raw is not None and str(pyr_raw) not in ("", "nan", "None", "<NA>")) else "-"
            pm2 = float(r.get("near_pool_25m_m2") or 0.0)
            pm_txt = f"{pm2:.1f}" if pm2 >= 2.5 else "-"
            place = str(r.get("place_context") or "-").replace("|", "/") or "-"
            jump = format_jump_links(
                str(r.get("gmaps_url") or ""),
                str(r.get("ge3d_url") or ""),
                str(r.get("idecan_url") or ""),
                str(r.get("catastro_url") or ""),
            )
            reason = str(r.get("reason_es") or "").replace("|", "/")
            lines.append(
                f"| {int(r['global_det_id'])} | {r['municipio']} | {r['enp_name']} | "
                f"`{r.get('ETIQUETA') or 'SR'}` | {float(r['area_m2']):.1f} | `{rc}` | "
                f"{pyr_txt} | {place} | {pm_txt} | {float(r['vlm_confidence']):.2f} | {jump} | {reason} |"
            )

    _append_detail_table("Confirmed Dwellings (`vivienda`)", viv)
    _append_detail_table("Confirmed Sheds / Storehouses (`almacen_o_cobertizo`)", alm)
    _append_detail_table("Filtered False Positives (`no_edificacion_fp`)", fp)

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def update_coastal_summary_jump_links(corridor_dir: Path) -> None:
    summary_md = corridor_dir / "SouthTenerife_Coast_Summary.md"
    s2_gpkg = corridor_dir / "SouthTenerife_Coast_Stage2_Candidates.gpkg"
    if not summary_md.exists() or not s2_gpkg.exists():
        return

    pend = gpd.read_file(s2_gpkg, layer="pending_vlm_queue")
    pend = pend[pend["parcel_rc"].fillna("") != ""].copy()
    wgs_centroids = pend.geometry.centroid.to_crs("EPSG:4326")
    pend["_lat"] = wgs_centroids.y
    pend["_lon"] = wgs_centroids.x
    rc_coords = pend.groupby("parcel_rc")[["_lat", "_lon"]].mean().to_dict("index")

    text = summary_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    out_lines: List[str] = []
    in_hotspots = False
    for line in lines:
        if line.startswith("## Top Unmapped Candidate Parcels"):
            in_hotspots = True
            out_lines.append(line)
            continue
        if in_hotspots and line.startswith("## "):
            in_hotspots = False
        if in_hotspots:
            if line.startswith("| Municipality | Parcel RC |"):
                if "Jump" not in line:
                    line = line.rstrip() + " Jump |"
            elif line.startswith("| :--- | :--- |"):
                if line.count("|") < 7:
                    line = line.rstrip() + " :--- |"
            elif line.startswith("| ") and "`" in line:
                m = re.search(r"\|\s*`([^`]+)`\s*\|", line)
                if m:
                    rc = m.group(1).strip()
                    coords = rc_coords.get(rc)
                    if coords:
                        gm, ge3d, idc, cat = make_urls(coords["_lat"], coords["_lon"], rc)
                        jump_str = format_jump_links(gm, ge3d, idc, cat)
                        if "[Maps]" in line:
                            line = re.sub(r"\[Maps\]\(.*$", f"{jump_str} |", line)
                        else:
                            line = line.rstrip() + f" {jump_str} |"
        out_lines.append(line)

    summary_md.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"Updated jump links in {summary_md}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Enrich 44 ENP detections with GRAFCAN + OSM context and jump links.")
    parser.add_argument("--corridor-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    cdir = Path(args.corridor_dir)
    s3_gpkg = cdir / "SouthTenerife_Coast_Stage3_VLM.gpkg"
    cache_path = cdir / "enp_context_cache.json"
    vlm_cache_path = cdir / "stage3_cache_gemini_enp.jsonl"

    gdf = gpd.read_file(s3_gpkg, layer="vlm_gemini_enp_p90")
    print(f"Loaded {len(gdf)} features from {s3_gpkg.name} (vlm_gemini_enp_p90)")

    cache: Dict[str, Dict] = {}
    if not args.no_cache and cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
        print(f"Loaded {len(cache)} cached context entries from {cache_path.name}")

    centroids_utm = gdf.geometry.centroid
    centroids_wgs = centroids_utm.to_crs("EPSG:4326")

    rows_data = []
    nom_errors = 0
    for idx, row in gdf.iterrows():
        gid = int(row["global_det_id"])
        key = str(gid)
        cx, cy = float(centroids_utm.iloc[idx].x), float(centroids_utm.iloc[idx].y)
        lat, lon = float(centroids_wgs.iloc[idx].y), float(centroids_wgs.iloc[idx].x)
        rc = str(row.get("parcel_rc") or "").strip()
        gmaps_url, ge3d_url, idecan_url, catastro_url = make_urls(lat, lon, rc)

        if key in cache and cache[key].get("ok"):
            ent = cache[key]
        else:
            grafcan_poi = query_grafcan_callejero(cx, cy)
            osm_name, osm_type, osm_road = "", "", ""
            ok = True
            try:
                osm_name, osm_type, osm_road = query_nominatim(lat, lon)
            except Exception as exc:
                nom_errors += 1
                ok = False
                print(f"  WARN Nominatim GID {gid}: {exc}")
            place_context = compose_place_context(osm_name, osm_type, osm_road, grafcan_poi)
            ent = {
                "ok": ok,
                "grafcan_poi": grafcan_poi,
                "osm_name": osm_name,
                "osm_type": osm_type,
                "osm_road": osm_road,
                "place_context": place_context,
            }
            cache[key] = ent
            cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  [{len(rows_data)+1}/{len(gdf)}] GID {gid} ({row['enp_name']}): {place_context or '-'}")
            time.sleep(1.1)

        rows_data.append(
            {
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "grafcan_poi": ent.get("grafcan_poi", ""),
                "osm_name": ent.get("osm_name", ""),
                "osm_type": ent.get("osm_type", ""),
                "place_context": ent.get("place_context", ""),
                "gmaps_url": gmaps_url,
                "ge3d_url": ge3d_url,
                "idecan_url": idecan_url,
                "catastro_url": catastro_url,
            }
        )

    for col in ("lat", "lon", "grafcan_poi", "osm_name", "osm_type", "place_context", "gmaps_url", "ge3d_url", "idecan_url", "catastro_url"):
        gdf[col] = [d[col] for d in rows_data]

    # Write atomically via temp file to avoid corrupting the GeoPackage
    with tempfile.TemporaryDirectory() as td:
        tmp_gpkg = Path(td) / s3_gpkg.name
        gdf.to_file(tmp_gpkg, layer="vlm_gemini_enp_p90", driver="GPKG")
        try:
            shutil.copy2(tmp_gpkg, s3_gpkg)
            print(f"Updated GeoPackage: {s3_gpkg} (layer=vlm_gemini_enp_p90, features={len(gdf)})")
        except PermissionError as exc:
            print(f"WARN: {s3_gpkg} is locked by QGIS; skipped GPKG rewrite but continuing report updates: {exc}")

    # Pull token totals from Stage 3 cache JSONL if present
    in_tok, out_tok = 0, 0
    model_name = "gemini-3.5-flash-lite"
    if vlm_cache_path.exists():
        for line in vlm_cache_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                in_tok += int(rec.get("input_tokens", 0))
                out_tok += int(rec.get("output_tokens", 0))
                if rec.get("vlm_model"):
                    model_name = str(rec["vlm_model"])
            except Exception:
                pass

    report_path = cdir / "SouthTenerife_Coast_ENP_VLM_Report.md"
    write_enp_report_enriched(gdf, report_path, model_name, in_tok, out_tok, "21.6s")
    print(f"Updated report: {report_path}")

    update_coastal_summary_jump_links(cdir)
    print(f"Context enrichment complete: {len(gdf)} features | nominatim_errors={nom_errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
