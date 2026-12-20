"""Export Urban Aerial Police Stage 3 + Stage 0 results to a reusable Leaflet web bundle.

Produces:
  <out-dir>/data/stage3_detections.geojson
  <out-dir>/data/stage0_catastro_sr.geojson
  <out-dir>/data/metadata.json
  <out-dir>/cards/det_XXXX.jpg  (lightweight dual-view thumbnails)
  <out-dir>/img/poc_el_fraile.jpg (optional PoC overview image)

Re-run this script for any new threshold preset (e.g. balanced_p80) or municipality
(e.g. Granadilla de Abona) and map.html automatically updates from the exported JSON.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Dict, List

import geopandas as gpd
from PIL import Image
from shapely.geometry import box


FEATURED_IDS = [168, 93, 26, 14, 88, 128, 3]


def _round_coords(geom_dict: Dict, decimals: int = 6) -> Dict:
    def _r(obj):
        if isinstance(obj, float):
            return round(obj, decimals)
        if isinstance(obj, list):
            return [_r(x) for x in obj]
        return obj

    return {"type": geom_dict["type"], "coordinates": _r(geom_dict["coordinates"])}


def _clean_val(val):
    if val is None:
        return None
    if isinstance(val, bool):
        return bool(val)
    if isinstance(val, (int, str)):
        return val
    try:
        import math

        fv = float(val)
        if math.isnan(fv) or math.isinf(fv):
            return None
        return round(fv, 3)
    except Exception:
        return str(val)


def export_compact_geojson(gdf: gpd.GeoDataFrame, cols: List[str], out_path: Path, decimals: int = 6) -> None:
    gdf_wgs = gdf.to_crs("EPSG:4326").copy()
    feats = []
    for _, row in gdf_wgs.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        props = {}
        for c in cols:
            if c in gdf_wgs.columns:
                props[c] = _clean_val(row[c])
        geom = _round_coords(row.geometry.__geo_interface__, decimals=decimals)
        feats.append({"type": "Feature", "geometry": geom, "properties": props})
    fc = {"type": "FeatureCollection", "features": feats}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(fc, fh, ensure_ascii=False, separators=(",", ":"))


def build_thumbnails(
    gdf: gpd.GeoDataFrame,
    cards_src_dir: Path,
    cards_out_dir: Path,
    thumb_w: int,
    quality: int = 68,
) -> Dict[int, str]:
    cards_out_dir.mkdir(parents=True, exist_ok=True)
    thumb_map: Dict[int, str] = {}
    for _, row in gdf.iterrows():
        did = int(row["det_id"])
        src_p = cards_src_dir / f"det_{did:04d}.jpg"
        if not src_p.exists():
            continue
        out_p = cards_out_dir / f"det_{did:04d}.jpg"
        with Image.open(src_p) as im:
            im = im.convert("RGB")
            ratio = thumb_w / float(im.width)
            new_h = max(1, int(round(im.height * ratio)))
            im = im.resize((thumb_w, new_h), Image.Resampling.LANCZOS)
            im.save(out_p, format="JPEG", quality=quality, optimize=True)
        thumb_map[did] = f"cards/det_{did:04d}.jpg"
    return thumb_map


def export_poc_image(src_png: Path, out_jpg: Path, max_w: int = 1400, quality: int = 82) -> bool:
    if not src_png.exists():
        return False
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src_png) as im:
        im = im.convert("RGB")
        if im.width > max_w:
            new_h = int(round(im.height * (max_w / float(im.width))))
            im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
        im.save(out_jpg, format="JPEG", quality=quality, optimize=True)
    return True


def main() -> int:
    default_proj = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Export Stage 3 + Stage 0 GIS outputs to Leaflet web bundle.")
    parser.add_argument("--project-dir", default=str(default_proj))
    parser.add_argument(
        "--out-dir",
        default=r"C:\dev\Canary-Islands-Land-Classification\Tareas\Trabajo_Fin_Asignatura",
    )
    parser.add_argument("--stage3-gpkg", default="Stage3_VLM_Verified.gpkg")
    parser.add_argument("--stage3-layer", default="vlm_gemini_v3_3cls_fs_strict_p90")
    parser.add_argument("--stage0-gpkg", default="Stage0_Arona_Rural_Audit.gpkg")
    parser.add_argument("--stage0-layer", default="sr_buildings_flagged")
    parser.add_argument("--cards-dir", default="vlm_cards_ctx")
    parser.add_argument("--aoi-name", default="El Fraile (Arona, Tenerife)")
    parser.add_argument("--thumb-w", type=int, default=480)
    parser.add_argument("--stage0-pad-m", type=float, default=150.0)
    parser.add_argument("--featured-ids", default="")
    args = parser.parse_args()

    proj_dir = Path(args.project_dir)
    out_dir = Path(args.out_dir)
    s3_path = proj_dir / args.stage3_gpkg
    s0_path = proj_dir / args.stage0_gpkg
    cards_src_dir = proj_dir / args.cards_dir

    s3 = gpd.read_file(s3_path, layer=args.stage3_layer)
    if s3.crs is None:
        raise RuntimeError(f"Missing CRS on {s3_path} ({args.stage3_layer})")

    # Build lightweight web thumbnails
    thumb_map = build_thumbnails(s3, cards_src_dir, out_dir / "cards", thumb_w=args.thumb_w)
    s3["card_thumb"] = s3["det_id"].map(lambda i: thumb_map.get(int(i), ""))

    # Round numeric fields cleanly for compact GeoJSON
    for c in ["area_m2", "near_pool_25m_m2", "green_roof_pct", "pool_in_pct", "pool_in_max_cc_m2"]:
        if c in s3.columns:
            s3[c] = s3[c].astype(float).round(2)
    if "vlm_confidence" in s3.columns:
        s3["vlm_confidence"] = s3["vlm_confidence"].astype(float).round(2)

    s3_cols = [
        "det_id",
        "vlm_class",
        "is_real_building",
        "vlm_confidence",
        "area_m2",
        "ETIQUETA",
        "parcel_rc",
        "near_pool_25m_m2",
        "green_roof_pct",
        "roof_obs",
        "context_obs",
        "reason_es",
        "vlm_model",
        "card_thumb",
    ]
    export_compact_geojson(s3, s3_cols, out_dir / "data" / "stage3_detections.geojson", decimals=6)

    # Export clipped Stage 0 Catastro SR footprints in AOI bbox (+pad)
    s0_count = 0
    if s0_path.exists():
        minx, miny, maxx, maxy = s3.total_bounds
        aoi_box = box(minx - args.stage0_pad_m, miny - args.stage0_pad_m, maxx + args.stage0_pad_m, maxy + args.stage0_pad_m)
        s0 = gpd.read_file(s0_path, layer=args.stage0_layer)
        if s0.crs != s3.crs:
            s0 = s0.to_crs(s3.crs)
        s0 = s0[s0.geometry.intersects(aoi_box)].copy()
        s0_cols = [c for c in ["reference", "currentUse", "ETIQUETA", "area_m2"] if c in s0.columns]
        # Compute area_m2 if absent
        if "area_m2" not in s0.columns:
            s0["area_m2"] = s0.geometry.area.round(1)
            s0_cols.append("area_m2")
        export_compact_geojson(s0, s0_cols, out_dir / "data" / "stage0_catastro_sr.geojson", decimals=6)
        s0_count = len(s0)

    poc_copied = export_poc_image(
        proj_dir / "PoC_Arona_ElFraile_Catastro_SR.png",
        out_dir / "img" / "poc_el_fraile.jpg",
    )

    # Auto-compute metadata.json so map.html stays fully reusable
    wgs_bounds = s3.to_crs("EPSG:4326").total_bounds  # minx, miny, maxx, maxy
    class_counts: Dict[str, int] = {}
    class_areas: Dict[str, float] = {}
    pool_near_by_class: Dict[str, int] = {}
    for cls, grp in s3.groupby("vlm_class"):
        class_counts[str(cls)] = int(len(grp))
        class_areas[str(cls)] = round(float(grp["area_m2"].sum()), 1)
        if "near_pool_25m_m2" in grp.columns:
            pool_near_by_class[str(cls)] = int((grp["near_pool_25m_m2"] >= 2.5).sum())

    zoning_matrix: Dict[str, Dict[str, int]] = {}
    if "ETIQUETA" in s3.columns:
        piv = s3.pivot_table(index="ETIQUETA", columns="vlm_class", values="det_id", aggfunc="count", fill_value=0)
        for z, r in piv.iterrows():
            zoning_matrix[str(z)] = {str(k): int(v) for k, v in r.items()}

    if args.featured_ids.strip():
        feat_ids = [int(x.strip()) for x in args.featured_ids.split(",") if x.strip()]
    else:
        present = set(s3["det_id"].astype(int).tolist())
        feat_ids = [i for i in FEATURED_IDS if i in present]

    featured_cases = []
    for fid in feat_ids:
        row = s3[s3["det_id"].astype(int) == fid].iloc[0]
        featured_cases.append(
            {
                "det_id": int(fid),
                "vlm_class": str(row["vlm_class"]),
                "area_m2": round(float(row["area_m2"]), 1),
                "label": f"ID {fid} - {row['vlm_class']} ({row['area_m2']:.0f} m2)",
            }
        )

    models_used = sorted(set(str(x) for x in s3["vlm_model"].dropna().tolist())) if "vlm_model" in s3.columns else []
    n_hsv = int((s3["vlm_model"] == "hsv_pool_filter").sum()) if "vlm_model" in s3.columns else 0

    meta = {
        "aoi_name": args.aoi_name,
        "layer_name": args.stage3_layer,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total_detections": int(len(s3)),
        "stage0_catastro_sr_count": int(s0_count),
        "auto_filtered_pools_hsv": n_hsv,
        "models_used": models_used,
        "class_counts": class_counts,
        "class_areas_m2": class_areas,
        "pool_near_25m_by_class": pool_near_by_class,
        "zoning_matrix": zoning_matrix,
        "bounds_swne": [
            round(float(wgs_bounds[1]), 6),
            round(float(wgs_bounds[0]), 6),
            round(float(wgs_bounds[3]), 6),
            round(float(wgs_bounds[2]), 6),
        ],
        "featured_cases": featured_cases,
    }
    meta_path = out_dir / "data" / "metadata.json"
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    # Size summary
    total_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    print(f"Exported web bundle to: {out_dir}")
    print(f"  stage3_detections.geojson: {len(s3)} features | thumbs={len(thumb_map)}")
    print(f"  stage0_catastro_sr.geojson: {s0_count} features | poc_img={poc_copied}")
    print(f"  metadata.json: {meta['class_counts']}")
    print(f"  Total output size: {total_bytes / (1024 * 1024):.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
