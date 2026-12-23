"""Pure-CPU HSV blue-pool scanner around Stage 0 Catastro 2_agriculture buildings.

Scans a 25 m ring around every 2_agriculture building in
SouthTenerife_Coast_Stage0_Audit.gpkg (0 GPU, 0 VLM tokens) using the verified
strict pool-blue HSV mask, restricted to land inside coastal_zones_2500m.

Outputs:
  - coastal_corridor/SouthTenerife_Coast_AgriPool_Audit.gpkg
      * agri_with_pool_25m
      * agri_nearby_pools
  - coastal_corridor/SouthTenerife_Coast_AgriPool_Report.md
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Dict, List, Tuple
import urllib.parse

import cv2
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask, shapes
from rasterio.windows import from_bounds
from shapely.geometry import box, shape
from shapely.validation import make_valid


def make_urls(lat: float, lon: float, refcat: str) -> Tuple[str, str, str, str]:
    gmaps = f"https://maps.google.com/?q={lat:.6f},{lon:.6f}&t=k&z=19"
    ge3d = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},100a,220d,35y,0h,45t,0r"
    idecan = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
    rc = str(refcat or "").strip()
    catastro = (
        f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={urllib.parse.quote(rc)}"
        if rc and rc != "-"
        else ""
    )
    return gmaps, ge3d, idecan, catastro


def classify_pool_size(area_m2: float) -> str:
    if area_m2 < 10.0:
        return "small_pool_or_jacuzzi"
    if area_m2 <= 150.0:
        return "swimming_pool"
    return "large_water_basin"


def deduplicate_pools(pools_gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if len(pools_gdf) == 0:
        return pools_gdf
    pools_sorted = pools_gdf.sort_values("pool_area_m2", ascending=False).reset_index(drop=True)
    sindex = pools_sorted.sindex
    keep_mask = np.ones(len(pools_sorted), dtype=bool)
    for i in range(len(pools_sorted)):
        if not keep_mask[i]:
            continue
        geom_i = pools_sorted.geometry.iloc[i]
        cand_idx = list(sindex.intersection(geom_i.bounds))
        for j in cand_idx:
            if j <= i or not keep_mask[j]:
                continue
            geom_j = pools_sorted.geometry.iloc[j]
            if not geom_i.intersects(geom_j):
                continue
            inter_area = geom_i.intersection(geom_j).area
            min_area = min(geom_i.area, geom_j.area)
            if min_area > 0 and (inter_area / min_area) > 0.50:
                keep_mask[j] = False
    return pools_sorted[keep_mask].reset_index(drop=True)


def format_jump(gmaps: str, ge3d: str, idecan: str, cat: str) -> str:
    parts = [f"[Maps]({gmaps})", f"[GE 3D]({ge3d})", f"[IDECan]({idecan})"]
    if cat:
        parts.append(f"[Cat]({cat})")
    return " \\| ".join(parts)


def write_report(
    scanned_count: int,
    flagged_gdf: gpd.GeoDataFrame,
    pools_gdf: gpd.GeoDataFrame,
    elapsed_s: float,
    report_path: Path,
) -> None:
    enp_hits = flagged_gdf[flagged_gdf["enp_name"].fillna("") != ""].copy()
    swim_hits = flagged_gdf[flagged_gdf["pool_size_class"] == "swimming_pool"].copy()
    cls_counts = flagged_gdf["pool_size_class"].value_counts().to_dict() if len(flagged_gdf) else {}
    pool_cls_counts = pools_gdf["pool_size_class"].value_counts().to_dict() if len(pools_gdf) else {}

    lines = [
        "# South & West Tenerife Coastal Corridor - Stage 0b Agricultural Pool Audit",
        "",
        f"Generated: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Method: pure-CPU HSV blue-pool ring (`25 m`, `0` GPU, `0` VLM tokens, `{elapsed_s:.1f}s`).",
        "",
        "> **Inside QGIS (`SouthTenerife_Coast.qgs`):** Open group **`Stage 0b - Agricultural Pool Audit`** (`Agri_Fraud_Suspects_With_Pool` and `Detected_Pools_Near_Agri`). Press **`Ctrl+7`** to jump to `ENP - Agri + Pool Suspects`, or click any building with the **Open in Google Earth 3D** Action.",
        "",
        "## Summary Totals",
        f"- **`2_agriculture` Catastro buildings scanned:** **`{scanned_count}`**",
        f"- **Flagged with blue pool/water (`>= 2.5 m2` within `25 m`):** **`{len(flagged_gdf)}`** (`{100.0 * len(flagged_gdf) / max(scanned_count, 1):.1f}%`)",
        f"  - `swimming_pool` (`10-150 m2`): **`{cls_counts.get('swimming_pool', 0)}`** buildings",
        f"  - `small_pool_or_jacuzzi` (`2.5-10 m2`): **`{cls_counts.get('small_pool_or_jacuzzi', 0)}`** buildings",
        f"  - `large_water_basin` (`>150 m2`): **`{cls_counts.get('large_water_basin', 0)}`** buildings",
        f"- **Inside Protected Natural Areas (ENP):** **`{len(enp_hits)}`** buildings",
        f"- **Deduplicated pool polygons extracted:** **`{len(pools_gdf)}`** (`swimming_pool`: `{pool_cls_counts.get('swimming_pool', 0)}`, `small_pool_or_jacuzzi`: `{pool_cls_counts.get('small_pool_or_jacuzzi', 0)}`, `large_water_basin`: `{pool_cls_counts.get('large_water_basin', 0)}`)",
        "",
        "## Breakdown by Municipality",
        "",
        "| Municipality | Flagged Blds | Swimming Pool | Small/Jacuzzi | Large Basin | ENP Hits |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]

    if len(flagged_gdf):
        for muni, sub in flagged_gdf.groupby("municipio"):
            vc = sub["pool_size_class"].value_counts().to_dict()
            enp_n = int((sub["enp_name"].fillna("") != "").sum())
            lines.append(
                f"| {muni} | **{len(sub)}** | {vc.get('swimming_pool', 0)} | "
                f"{vc.get('small_pool_or_jacuzzi', 0)} | {vc.get('large_water_basin', 0)} | {enp_n} |"
            )

    lines.extend([
        "",
        f"## ENP `2_agriculture` Buildings with Nearby Pool/Water ({len(enp_hits)})",
        "",
        "| Reference | Municipality | ENP | Zone | Built | Bld m2 | Max Pool m2 | Class | Dist m | Jump |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | :--- | ---: | :--- |",
    ])
    if len(enp_hits) == 0:
        lines.append("| - | None | - | - | - | - | - | - | - | - |")
    else:
        for _, r in enp_hits.sort_values(["max_pool_m2"], ascending=False).iterrows():
            j = format_jump(r["gmaps_url"], r["ge3d_url"], r["idecan_url"], r["catastro_url"])
            yr_raw = r.get("construction_year")
            yr_txt = str(int(yr_raw)) if (yr_raw is not None and str(yr_raw) not in ("", "nan", "None", "<NA>")) else "-"
            lines.append(
                f"| `{r['reference']}` | {r['municipio']} | {r['enp_name']} | `{r['ETIQUETA']}` | "
                f"{yr_txt} | {r['area_m2']:.1f} | **{r['max_pool_m2']:.1f}** | `{r['pool_size_class']}` | "
                f"{r['min_pool_dist_m']:.1f} | {j} |"
            )

    lines.extend([
        "",
        f"## Top 30 Coastal `2_agriculture` Buildings with `swimming_pool` (10-150 m2) (total={len(swim_hits)})",
        "",
        "| Reference | Municipality | ENP | Zone | Built | Bld m2 | Max Pool m2 | Pools | Dist m | Jump |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
    ])
    if len(swim_hits) == 0:
        lines.append("| - | None | - | - | - | - | - | - | - | - |")
    else:
        top30 = swim_hits.sort_values(
            by=["enp_name", "max_pool_m2"],
            key=lambda s: s.fillna("").ne("") if s.name == "enp_name" else s,
            ascending=[False, False],
        ).head(30)
        for _, r in top30.iterrows():
            enp_txt = r["enp_name"] if r["enp_name"] else "-"
            j = format_jump(r["gmaps_url"], r["ge3d_url"], r["idecan_url"], r["catastro_url"])
            yr_raw = r.get("construction_year")
            yr_txt = str(int(yr_raw)) if (yr_raw is not None and str(yr_raw) not in ("", "nan", "None", "<NA>")) else "-"
            lines.append(
                f"| `{r['reference']}` | {r['municipio']} | {enp_txt} | `{r['ETIQUETA']}` | "
                f"{yr_txt} | {r['area_m2']:.1f} | **{r['max_pool_m2']:.1f}** | {int(r['pool_count_25m'])} | "
                f"{r['min_pool_dist_m']:.1f} | {j} |"
            )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Pure-CPU HSV pool scanner for Stage 0 2_agriculture buildings.")
    parser.add_argument(
        "--corridor-dir",
        default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor",
    )
    parser.add_argument("--buffer-m", type=float, default=25.0)
    parser.add_argument("--min-pool-m2", type=float, default=2.5)
    args = parser.parse_args()

    t0 = time.time()
    cdir = Path(args.corridor_dir)
    s0_gpkg = cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg"
    out_gpkg = cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg"
    report_path = cdir / "SouthTenerife_Coast_AgriPool_Report.md"

    s0_summary = json.loads((cdir / "stage0_summary.json").read_text(encoding="utf-8"))
    slug_by_code = {str(item["codmun"]): item["slug"] for item in s0_summary}

    s0 = gpd.read_file(s0_gpkg, layer="sr_buildings_flagged")
    agri = s0[s0["currentUse"] == "2_agriculture"].copy().reset_index(drop=True)
    zones = gpd.read_file(s0_gpkg, layer="coastal_zones_2500m")
    print(f"Loaded {len(agri)} Stage 0 2_agriculture buildings across {agri['codmun'].nunique()} municipalities.")

    flagged_rows = []
    pool_rows = []

    for codmun, sub in agri.groupby("codmun"):
        codmun_s = str(codmun)
        slug = slug_by_code[codmun_s]
        vrt_path = cdir / f"{codmun_s}_{slug}_ortho_4083.vrt"
        if not vrt_path.exists():
            print(f"  WARN missing VRT: {vrt_path}")
            continue

        land_geom = zones[zones["codmun"].astype(str) == codmun_s].geometry.union_all()
        muni_hits = 0

        with rasterio.open(str(vrt_path)) as src:
            cb = src.bounds
            px_m2 = abs(float(src.transform.a) * float(src.transform.e))
            for _, row in sub.iterrows():
                geom = row.geometry
                minx, miny, maxx, maxy = geom.bounds
                cminx = max(cb.left, minx - args.buffer_m)
                cminy = max(cb.bottom, miny - args.buffer_m)
                cmaxx = min(cb.right, maxx + args.buffer_m)
                cmaxy = min(cb.top, maxy + args.buffer_m)
                if cmaxx <= cminx or cmaxy <= cminy:
                    continue

                win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
                if win.width < 4 or win.height < 4:
                    continue
                rgb_raw = src.read([1, 2, 3], window=win)
                if rgb_raw.size == 0 or rgb_raw.max() == 0:
                    continue
                rgb = np.transpose(rgb_raw, (1, 2, 0))
                wt = src.window_transform(win)

                hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
                h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
                r_ch = rgb[:, :, 0].astype(np.int16)
                g_ch = rgb[:, :, 1].astype(np.int16)
                b_ch = rgb[:, :, 2].astype(np.int16)

                # Strict pool-blue HSV mask (verified against green-painted roofs)
                pool_blue = (
                    (h >= 96)
                    & (h <= 128)
                    & (s >= 60)
                    & (v >= 75)
                    & ((b_ch - g_ch) >= 5)
                    & ((b_ch - r_ch) >= 25)
                )
                if not pool_blue.any():
                    continue

                ring_geom = geom.buffer(args.buffer_m).difference(geom).intersection(land_geom)
                if ring_geom.is_empty:
                    continue
                in_ring = ~geometry_mask([ring_geom], out_shape=rgb.shape[:2], transform=wt, all_touched=False)
                ring_pool = (pool_blue & in_ring).astype(np.uint8)
                if ring_pool.sum() * px_m2 < args.min_pool_m2:
                    continue

                num_cc, labels, stats, _ = cv2.connectedComponentsWithStats(ring_pool, connectivity=8)
                comp_polys = []
                for cid in range(1, num_cc):
                    area_m2 = float(stats[cid, cv2.CC_STAT_AREA]) * px_m2
                    if area_m2 < args.min_pool_m2:
                        continue
                    cmask = (labels == cid).astype(np.uint8)
                    geoms = [
                        make_valid(shape(g))
                        for g, val in shapes(cmask, mask=cmask == 1, transform=wt)
                        if val == 1
                    ]
                    if not geoms:
                        continue
                    pg = make_valid(geoms[0])
                    if len(geoms) > 1:
                        pg = make_valid(gpd.GeoSeries(geoms).union_all())
                    pg = pg.simplify(0.25, preserve_topology=True)
                    if pg.is_empty:
                        continue
                    p_area = float(pg.area) if pg.area >= args.min_pool_m2 else area_m2
                    p_cls = classify_pool_size(p_area)
                    dist_m = float(geom.distance(pg))
                    comp_polys.append((p_area, p_cls, dist_m, pg))

                if not comp_polys:
                    continue

                comp_polys.sort(key=lambda x: x[0], reverse=True)
                max_area, max_cls, _, _ = comp_polys[0]
                total_area = sum(x[0] for x in comp_polys)
                min_dist = min(x[2] for x in comp_polys)

                cent_wgs = gpd.GeoSeries([geom.centroid], crs="EPSG:4083").to_crs("EPSG:4326").iloc[0]
                lat, lon = float(cent_wgs.y), float(cent_wgs.x)
                gm, ge3d, idc, cat = make_urls(lat, lon, str(row.get("reference") or ""))

                f_rec = row.to_dict()
                f_rec.update(
                    {
                        "pool_count_25m": len(comp_polys),
                        "max_pool_m2": round(max_area, 1),
                        "total_pool_m2": round(total_area, 1),
                        "pool_size_class": max_cls,
                        "min_pool_dist_m": round(min_dist, 1),
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "gmaps_url": gm,
                        "ge3d_url": ge3d,
                        "idecan_url": idc,
                        "catastro_url": cat,
                    }
                )
                flagged_rows.append(f_rec)
                muni_hits += 1

                for p_area, p_cls, _, pg in comp_polys:
                    pool_rows.append(
                        {
                            "source_ref": str(row.get("reference") or ""),
                            "codmun": codmun_s,
                            "municipio": str(row.get("municipio") or ""),
                            "enp_name": str(row.get("enp_name") or ""),
                            "pool_area_m2": round(p_area, 1),
                            "pool_size_class": p_cls,
                            "geometry": pg,
                        }
                    )

        print(f"  {codmun_s}_{slug}: scanned={len(sub)} | flagged_with_pool={muni_hits}")

    flagged_gdf = gpd.GeoDataFrame(flagged_rows, crs="EPSG:4083")
    if len(flagged_gdf):
        flagged_gdf["_enp_rank"] = flagged_gdf["enp_name"].fillna("").ne("").astype(int)
        flagged_gdf["_swim_rank"] = (flagged_gdf["pool_size_class"] == "swimming_pool").astype(int)
        flagged_gdf = (
            flagged_gdf.sort_values(["_enp_rank", "_swim_rank", "max_pool_m2"], ascending=[False, False, False])
            .drop(columns=["_enp_rank", "_swim_rank"])
            .reset_index(drop=True)
        )

    pools_gdf = gpd.GeoDataFrame(pool_rows, crs="EPSG:4083")
    raw_pool_count = len(pools_gdf)
    pools_gdf = deduplicate_pools(pools_gdf)

    if out_gpkg.exists():
        out_gpkg.unlink()
    flagged_gdf.to_file(out_gpkg, layer="agri_with_pool_25m", driver="GPKG")
    pools_gdf.to_file(out_gpkg, layer="agri_nearby_pools", driver="GPKG")

    elapsed_s = time.time() - t0
    write_report(len(agri), flagged_gdf, pools_gdf, elapsed_s, report_path)

    enp_n = int((flagged_gdf["enp_name"].fillna("") != "").sum()) if len(flagged_gdf) else 0
    print(f"\n=== AGRI POOL AUDIT SUMMARY ===")
    print(f"Scanned: {len(agri)} | Flagged: {len(flagged_gdf)} | ENP hits: {enp_n} | Runtime: {elapsed_s:.1f}s")
    if len(flagged_gdf):
        print("By pool_size_class:", flagged_gdf["pool_size_class"].value_counts().to_dict())
        has_74 = "38001A01100074" in set(flagged_gdf["reference"].astype(str))
        print(f"Check 38001A01100074 (Barranco de Erques) caught: {has_74}")
    print(f"Pools raw={raw_pool_count} -> deduplicated={len(pools_gdf)}")
    print(f"Saved GPKG: {out_gpkg}")
    print(f"Saved Report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
