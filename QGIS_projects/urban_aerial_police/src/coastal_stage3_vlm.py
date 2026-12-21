"""Stage 3 Gemini VLM Auditor for the South & West Tenerife Coastal Corridor.

Reuses the verified Stage 3 v3 dual-view prompt, JSON schema, 3-class taxonomy,
and 6 held-out El Fraile visual exemplars from src/vlm_audit_detections.py.

Never prints or logs GEMINI_API_KEY.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import threading
import time
from typing import Dict, List, Tuple

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import box

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from vlm_audit_detections import (  # noqa: E402
    _resize_jpeg_bytes,
    call_gemini_audit,
    get_font,
    load_cache,
    load_config,
    prepare_exemplars,
    render_audit_card,
    resolve_path,
)


def _window_is_black(vrt_path: str, geom) -> bool:
    with rasterio.open(vrt_path) as src:
        cb = src.bounds
        minx, miny, maxx, maxy = geom.bounds
        cminx = max(cb.left, minx - 2.0)
        cminy = max(cb.bottom, miny - 2.0)
        cmaxx = min(cb.right, maxx + 2.0)
        cmaxy = min(cb.top, maxy + 2.0)
        if cmaxx <= cminx or cmaxy <= cminy:
            return True
        win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
        arr = src.read([1, 2, 3], window=win)
        if arr.size == 0:
            return True
        return bool(np.max(arr) == 0)


def write_enp_report(
    gdf: gpd.GeoDataFrame,
    report_path: Path,
    model_name: str,
    elapsed_s: float,
    total_in_tok: int,
    total_out_tok: int,
    failed_count: int,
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
        f"Generated: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Model: `{model_name}` | Cards: `896x448` dual-view + 6-shot exemplars.",
        "",
        "## Summary Totals",
        f"- **Audited ENP candidates:** `{len(gdf)}` (`failed={failed_count}`, runtime=`{elapsed_s:.1f}s`)",
        f"- **Tokens:** input=`{total_in_tok:,}` | output=`{total_out_tok:,}` | total=`{total_in_tok + total_out_tok:,}`",
        f"- **`vivienda` (dwelling):** **`{counts.get('vivienda', 0)}`** (`{areas.get('vivienda', 0.0):.1f} m2`, pool/jacuzzi <=25 m: `{viv_pool}/{len(viv)}`)",
        f"- **`almacen_o_cobertizo` (shed/warehouse):** **`{counts.get('almacen_o_cobertizo', 0)}`** (`{areas.get('almacen_o_cobertizo', 0.0):.1f} m2`, pool/jacuzzi <=25 m: `{alm_pool}/{len(alm)}`)",
        f"- **`no_edificacion_fp` (false positive/pool):** **`{counts.get('no_edificacion_fp', 0)}`** (`{areas.get('no_edificacion_fp', 0.0):.1f} m2`)",
        "",
        "## Breakdown by Protected Natural Area (ENP)",
        "",
        "| ENP Name | Category | Municipality | Total | `vivienda` | `almacen_o_cobertizo` | `no_edificacion_fp` |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
    ]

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
        lines.append(
            f"| {r['enp_name']} | {r['enp_cat']} | {r['municipio']} | {int(r['total'])} | "
            f"**{int(r['vivienda'])}** | {int(r['almacen_o_cobertizo'])} | {int(r['no_edificacion_fp'])} |"
        )

    def _append_detail_table(title: str, sub: gpd.GeoDataFrame) -> None:
        lines.extend([
            "",
            f"## {title} ({len(sub)})",
            "",
            "| GID | Municipality | ENP | Zone | Area (m2) | Parcel RC | Pool 25m (m2) | Conf | Reason (ES) |",
            "| ---: | :--- | :--- | :--- | ---: | :--- | ---: | ---: | :--- |",
        ])
        if len(sub) == 0:
            lines.append("| - | None | - | - | - | - | - | - | - |")
            return
        sub_s = sub.sort_values(["enp_name", "area_m2"], ascending=[True, False])
        for _, r in sub_s.iterrows():
            rc = str(r.get("parcel_rc") or "-") or "-"
            pm2 = float(r.get("near_pool_25m_m2") or 0.0)
            pm_txt = f"{pm2:.1f}" if pm2 >= 2.5 else "-"
            reason = str(r.get("reason_es") or "").replace("|", "/")
            lines.append(
                f"| {int(r['global_det_id'])} | {r['municipio']} | {r['enp_name']} | "
                f"`{r.get('ETIQUETA') or 'SR'}` | {float(r['area_m2']):.1f} | `{rc}` | "
                f"{pm_txt} | {float(r['vlm_confidence']):.2f} | {reason} |"
            )

    _append_detail_table("Confirmed Dwellings (`vivienda`)", viv)
    _append_detail_table("Confirmed Sheds / Storehouses (`almacen_o_cobertizo`)", alm)
    _append_detail_table("Filtered False Positives (`no_edificacion_fp`)", fp)

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 3 Gemini VLM auditor for Tenerife Coastal Corridor.")
    parser.add_argument("--config", default=str(SCRIPT_DIR.parent / "config.yaml"))
    parser.add_argument("--corridor-dir", default=str(SCRIPT_DIR.parent / "coastal_corridor"))
    parser.add_argument("--subset", choices=["enp", "all"], default="enp")
    parser.add_argument("--codmun", default="", help="Optional comma-separated municipality codes.")
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--rebuild-cards", action="store_true")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()

    from google import genai

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        raise RuntimeError("Neither GEMINI_API_KEY nor GOOGLE_API_KEY is set in environment.")

    t0 = time.time()
    cfg = load_config(args.config)
    base_dir = os.path.dirname(os.path.abspath(args.config))
    corridor_dir = Path(args.corridor_dir)
    s2 = cfg["stage2"]
    s3 = cfg["stage3"]

    in_gpkg = corridor_dir / "SouthTenerife_Coast_Stage2_Candidates.gpkg"
    out_gpkg = corridor_dir / "SouthTenerife_Coast_Stage3_VLM.gpkg"
    out_layer = f"vlm_gemini_{args.subset}_p90"
    cards_dir = corridor_dir / f"vlm_cards_{args.subset}"
    cache_path = corridor_dir / f"stage3_cache_gemini_{args.subset}.jsonl"
    cards_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Coastal Stage 3 VLM | subset={args.subset} | model={args.model} ===")
    gdf = gpd.read_file(in_gpkg, layer="pending_vlm_queue")
    if args.subset == "enp":
        gdf = gdf[gdf["enp_name"].fillna("") != ""].copy()
    if args.codmun.strip():
        codes = {c.strip() for c in args.codmun.split(",") if c.strip()}
        gdf = gdf[gdf["codmun"].astype(str).isin(codes)].copy()
    gdf = gdf.sort_values("global_det_id").reset_index(drop=True)
    print(f"  Candidates selected: {len(gdf)}")
    if len(gdf) == 0:
        raise RuntimeError("No candidates selected for Stage 3.")

    if args.subset == "enp":
        print("  By municipality:", gdf["municipio"].value_counts().to_dict())
        print("  By ENP:", gdf["enp_name"].value_counts().to_dict())

    # Card parameters matching El Fraile v3 config
    card_kwargs = {
        "crop_px": int(s3.get("crop_px", 512)),
        "pad_m": float(s3.get("pad_m", 18.0)),
        "max_crop_m": float(s3.get("max_crop_m", 64.0)),
        "card_mode": str(s3.get("card_mode", "dual_context")),
        "panel_px": int(s3.get("panel_px", 448)),
        "close_pad_m": float(s3.get("close_pad_m", 8.0)),
        "close_min_m": float(s3.get("close_min_m", 22.0)),
        "close_max_m": float(s3.get("close_max_m", 48.0)),
        "context_pad_m": float(s3.get("context_pad_m", 36.0)),
        "context_min_m": float(s3.get("context_min_m", 84.0)),
        "context_max_m": float(s3.get("context_max_m", 130.0)),
    }
    few_shot_panel_px = int(s3.get("few_shot_panel_px", 336))
    font = get_font(14 if card_kwargs["card_mode"] == "dual_context" else 15)

    # Load 6 held-out El Fraile visual exemplars
    el_fraile_cog = resolve_path(base_dir, str(cfg["aois"]["el_fraile"]["output_cog"]))
    el_fraile_s2_gpkg = resolve_path(base_dir, str(s3["input_gpkg"]))
    el_fraile_s2_layer = str(s3["input_layer"])
    el_fraile_catastro = str(s2["catastro_gpkg"])
    el_fraile_cards_dir = resolve_path(base_dir, str(s3["cards_dir"]))
    el_fraile_s2 = gpd.read_file(el_fraile_s2_gpkg, layer=el_fraile_s2_layer)
    with rasterio.open(el_fraile_cog) as ef_src:
        ef_bld = gpd.read_file(el_fraile_catastro, layer="buildings", bbox=tuple(ef_src.bounds)).to_crs(str(ef_src.crs))
        exemplars = prepare_exemplars(
            list(s3.get("few_shot_exemplars") or []),
            el_fraile_s2,
            ef_src,
            ef_bld,
            el_fraile_cards_dir,
            card_kwargs,
            font,
            rebuild_cards=False,
            pool_context_buf_m=float(s3.get("pool_context_buf_m", 25.0)),
            pool_near_min_cc_m2=float(s3.get("pool_near_min_cc_m2", 2.5)),
        )
    # Negate exemplar IDs so no coastal global_det_id can collide and drop a shot
    ex_b64_map: Dict[int, str] = {}
    for ex in exemplars:
        orig_id = ex["det_id"]
        ex["det_id"] = -abs(int(orig_id))
        ex_b64_map[ex["det_id"]] = _resize_jpeg_bytes(ex["card_path"], few_shot_panel_px)
    print(f"  Loaded {len(exemplars)} held-out El Fraile exemplars (negated IDs: {[e['det_id'] for e in exemplars]})")

    # Map codmun -> (slug, catastro_gpkg)
    s0_summary = json.loads((corridor_dir / "stage0_summary.json").read_text(encoding="utf-8"))
    muni_info = {str(item["codmun"]): (item["slug"], item["catastro_gpkg"]) for item in s0_summary}

    if args.no_cache:
        cached: Dict[int, Dict] = {}
        if cache_path.exists():
            cache_path.unlink()
        print("  --no-cache enabled: starting fresh.")
    else:
        cached = load_cache(str(cache_path))
        print(f"  Cached verdicts loaded: {len(cached)} from {cache_path.name}")

    # Render dual-view cards grouped by municipality
    card_paths: Dict[int, str] = {}
    cues_by_id: Dict[int, Dict[str, float]] = {}
    jobs: List[Tuple[int, float, str, float, float, str]] = []
    empty_raster_count = 0

    for codmun, sub in gdf.groupby("codmun"):
        codmun_s = str(codmun)
        slug, catastro_gpkg = muni_info[codmun_s]
        vrt_path = str(corridor_dir / f"{codmun_s}_{slug}_ortho_4083.vrt")
        minx, miny, maxx, maxy = sub.total_bounds
        clip_bbox = (minx - 150.0, miny - 150.0, maxx + 150.0, maxy + 150.0)
        print(f"  Rendering {len(sub)} card(s) for {codmun_s}_{slug} using {os.path.basename(vrt_path)} ...")

        with rasterio.open(vrt_path) as src:
            vrt_crs = str(src.crs)
            bld_gdf = gpd.read_file(catastro_gpkg, layer="buildings", bbox=clip_bbox).to_crs(vrt_crs)
            for _, row in sub.iterrows():
                gid = int(row["global_det_id"])
                cp = str((cards_dir / f"gdet_{gid:04d}.jpg").resolve())
                card_paths[gid] = cp
                cues_by_id[gid] = {
                    "pool_in_pct": float(row.get("pool_in_pct") or 0.0),
                    "pool_in_max_cc_m2": float(row.get("pool_in_max_cc_m2") or 0.0),
                    "near_pool_25m_m2": float(row.get("near_pool_25m_m2") or 0.0),
                    "green_roof_pct": float(row.get("green_roof_pct") or 0.0),
                }
                if args.rebuild_cards or not os.path.exists(cp):
                    if _window_is_black(vrt_path, row.geometry):
                        empty_raster_count += 1
                        print(f"    WARN: raster window appears empty/black for GID {gid} ({codmun_s}_{slug})")
                    row_copy = row.copy()
                    row_copy["det_id"] = gid
                    render_audit_card(src, row_copy, bld_gdf, out_path=cp, font=font, **card_kwargs)
                if gid not in cached:
                    sol = float(row["solidity"]) if row.get("solidity") is not None else 0.0
                    rect = float(row["rectangularity"]) if row.get("rectangularity") is not None else 0.0
                    jobs.append((gid, float(row["area_m2"]), str(row.get("ETIQUETA") or "SR"), sol, rect, cp))

    print(
        f"  Cards ready: {len(card_paths)} (empty_raster_warnings={empty_raster_count}) | "
        f"to audit via Gemini: {len(jobs)} | skipped_cached: {len(gdf) - len(jobs)}"
    )

    total_in_tok = sum(int(v.get("input_tokens", 0)) for v in cached.values())
    total_out_tok = sum(int(v.get("output_tokens", 0)) for v in cached.values())
    failed: List[Tuple[int, str]] = []

    if jobs:
        client = genai.Client()
        cache_lock = threading.Lock()
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            fut_map = {}
            for gid, area_m2, etiq, sol, rect, cp in jobs:
                with open(cp, "rb") as fh:
                    jb = fh.read()
                fut = ex.submit(
                    call_gemini_audit,
                    client,
                    args.model,
                    jb,
                    gid,
                    area_m2,
                    etiq,
                    sol,
                    rect,
                    args.max_retries,
                    exemplars,
                    ex_b64_map,
                    cues_by_id.get(gid),
                )
                fut_map[fut] = gid

            done = 0
            for fut in as_completed(fut_map):
                gid = fut_map[fut]
                done += 1
                try:
                    rec = fut.result()
                    with cache_lock:
                        cached[gid] = rec
                        total_in_tok += rec["input_tokens"]
                        total_out_tok += rec["output_tokens"]
                        with open(cache_path, "a", encoding="utf-8") as cf:
                            cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    if done <= 15 or done % 10 == 0 or done == len(jobs):
                        print(
                            f"  [{done}/{len(jobs)}] GID {gid}: {rec['vlm_class']} "
                            f"(conf={rec['confidence']}) -> {rec['reason_es']}"
                        )
                except Exception as exc:
                    failed.append((gid, str(exc)))
                    print(f"  ERROR GID {gid}: {exc}")

    # Join verdicts onto output GeoDataFrame
    gdf["roof_obs"] = gdf["global_det_id"].map(lambda i: cached.get(int(i), {}).get("roof_obs", ""))
    gdf["context_obs"] = gdf["global_det_id"].map(lambda i: cached.get(int(i), {}).get("context_obs", ""))
    gdf["vlm_class"] = gdf["global_det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_class", "error"))
    gdf["is_real_building"] = gdf["global_det_id"].map(
        lambda i: bool(cached.get(int(i), {}).get("is_real_building", False))
    )
    gdf["vlm_confidence"] = gdf["global_det_id"].map(lambda i: float(cached.get(int(i), {}).get("confidence", 0.0)))
    gdf["reason_es"] = gdf["global_det_id"].map(lambda i: cached.get(int(i), {}).get("reason_es", ""))
    gdf["card_path"] = gdf["global_det_id"].map(lambda i: card_paths.get(int(i), ""))
    gdf["vlm_model"] = gdf["global_det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_model", args.model))

    gdf.to_file(out_gpkg, layer=out_layer, driver="GPKG")
    elapsed_s = time.time() - t0

    if args.subset == "enp":
        report_path = corridor_dir / "SouthTenerife_Coast_ENP_VLM_Report.md"
        write_enp_report(gdf, report_path, args.model, elapsed_s, total_in_tok, total_out_tok, len(failed))
        print(f"  Report written: {report_path}")

    print(f"\n=== COASTAL STAGE 3 SUMMARY ({out_layer}) ===")
    print(f"Runtime: {elapsed_s:.1f}s | failed={len(failed)} | empty_raster_warnings={empty_raster_count}")
    print(f"Tokens: input={total_in_tok} | output={total_out_tok} | total={total_in_tok + total_out_tok}")
    print("By vlm_class:", gdf["vlm_class"].value_counts().to_dict())
    print(f"Output GeoPackage: {out_gpkg} (layer={out_layer}, features={len(gdf)})")
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
