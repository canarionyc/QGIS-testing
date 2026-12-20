"""Municipality-by-municipality coastal orthophoto tile cacher and VRT builder.

Reuses the fixed 256 m metric grid (EPSG:32628, 0.125 m/px) and shared cache
directory from fetch_ortho_tiles.py / config.yaml, downloads ONLY tiles that
intersect each municipality's 2.5 km coastal polygon, builds a zero-copy
EPSG:4083 VRT per municipality for Stage 2 CV, and optionally rebuilds the
master cascading VRT for QGIS.

Run with OSGeo4W PyQGIS Python:
    C:\\OSGeo4W\\bin\\python-qgis-ltr.bat src/coastal_ortho_cache.py --codmuns 38032,38011,38004,38020,38012,38005
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import sys
import time
from typing import Dict, List, Tuple

from osgeo import gdal, ogr

# Ensure sibling import of fetch_ortho_tiles
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import fetch_ortho_tiles as fot  # noqa: E402

gdal.UseExceptions()
ogr.UseExceptions()


def build_muni_4083_vrt(tile_paths: List[str], out_vrt: str, output_crs: str, gsd_m: float) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_vrt)), exist_ok=True)
    src_vrt = out_vrt.replace("_ortho_4083.vrt", "_ortho_32628.vrt")
    tmp_src = src_vrt + ".tmp.vrt"
    tmp_warp = out_vrt + ".tmp.vrt"
    try:
        ds = gdal.BuildVRT(tmp_src, tile_paths)
        ds.FlushCache()
        ds = None
        os.replace(tmp_src, src_vrt)

        wds = gdal.Warp(
            tmp_warp,
            src_vrt,
            format="VRT",
            dstSRS=output_crs,
            xRes=gsd_m,
            yRes=gsd_m,
            resampleAlg="bilinear",
            targetAlignedPixels=True,
        )
        wds.FlushCache()
        wds = None
        os.replace(tmp_warp, out_vrt)
    finally:
        for tp in (tmp_src, tmp_warp):
            if os.path.exists(tp):
                try:
                    os.remove(tp)
                except OSError:
                    pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Cache GRAFCAN 0.125 m/px coastal tiles per municipality.")
    parser.add_argument("--config", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\config.yaml")
    parser.add_argument("--corridor-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    parser.add_argument("--codmuns", default="", help="Comma-separated list of codmuns to process.")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--buffer-m", type=float, default=64.0)
    parser.add_argument("--rebuild-master-vrt", action="store_true")
    parser.add_argument("--skip-overviews", action="store_true")
    args = parser.parse_args()

    cfg = fot.load_config(args.config)
    ortho_cfg = dict(cfg["ortho"])
    ortho_cfg["workers"] = args.workers
    wms_crs = str(ortho_cfg["wms_crs"])
    output_crs = str(ortho_cfg["output_crs"])
    gsd_m = float(ortho_cfg["gsd_m"])
    tile_px = int(ortho_cfg["tile_px"])
    tile_m = tile_px * gsd_m
    cache_dir = str(ortho_cfg["cache_dir"])
    os.makedirs(cache_dir, exist_ok=True)

    corridor_dir = Path(args.corridor_dir)
    stage0_summary_path = corridor_dir / "stage0_summary.json"
    if not stage0_summary_path.exists():
        raise RuntimeError(f"Missing {stage0_summary_path}. Run coastal_stage0_prepare.py first.")
    munis = json.loads(stage0_summary_path.read_text(encoding="utf-8"))
    sel = [x.strip() for x in args.codmuns.split(",") if x.strip()]
    if sel:
        munis = [m for m in munis if m["codmun"] in sel]

    print(f"=== Coastal Ortho Cache | {len(munis)} municipalities | workers={args.workers} ===")
    print(f"  Shared tile cache: {cache_dir}")

    t_all = time.time()
    stats_out: List[Dict] = []
    for idx, m in enumerate(munis, start=1):
        tm = time.time()
        code = m["codmun"]
        slug = m["slug"]
        mname = m["municipio"]
        stage0_gpkg = m["stage0_gpkg"]
        print(f"\n[{idx}/{len(munis)}] {code} {mname} ...")

        # Enumerate ONLY tiles intersecting the coastal_zone polygon (layer 0 in stage0_gpkg)
        tiles = fot.tiles_from_vector(stage0_gpkg, None, args.buffer_m, wms_crs, tile_m)
        tile_jobs = [(tb, os.path.join(cache_dir, f"E{int(tb[0])}_N{int(tb[1])}.tif")) for tb in tiles]
        print(f"  Intersecting coastal tiles: {len(tile_jobs)}")

        counts = {"cached": 0, "primary": 0, "fallback": 0}
        failed: List[Tuple[str, str]] = []
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            fut_map = {ex.submit(fot.fetch_single_tile, tb, tp, ortho_cfg): tp for tb, tp in tile_jobs}
            done = 0
            for fut in as_completed(fut_map):
                tp = fut_map[fut]
                done += 1
                try:
                    st = fut.result()
                    counts[st] += 1
                except Exception as exc:
                    failed.append((tp, str(exc)))
                    print(f"  ERROR {os.path.basename(tp)}: {exc}")
                if done % 50 == 0 or done == len(tile_jobs):
                    print(
                        f"  Progress {done}/{len(tile_jobs)} "
                        f"(cached={counts['cached']}, primary={counts['primary']}, fallback={counts['fallback']}, fail={len(failed)})"
                    )

        # Retry any transient failures once sequentially with polite pause
        if failed:
            print(f"  Retrying {len(failed)} failed tiles sequentially...")
            still_failed = []
            for tp, _ in failed:
                tb_match = next(tb for tb, p in tile_jobs if p == tp)
                time.sleep(1.0)
                try:
                    st = fot.fetch_single_tile(tb_match, tp, ortho_cfg)
                    counts[st] += 1
                except Exception as exc:
                    still_failed.append((tp, str(exc)))
                    print(f"  RETRY FAILED {os.path.basename(tp)}: {exc}")
            failed = still_failed

        valid_paths = [tp for _, tp in tile_jobs if fot.is_valid_cached_tile(tp)]
        vrt_4083 = str(corridor_dir / f"{code}_{slug}_ortho_4083.vrt")
        if valid_paths:
            build_muni_4083_vrt(valid_paths, vrt_4083, output_crs, gsd_m)

        rec = {
            "codmun": code,
            "slug": slug,
            "municipio": mname,
            "tiles_total": len(tile_jobs),
            "tiles_valid": len(valid_paths),
            "cached": counts["cached"],
            "primary": counts["primary"],
            "fallback": counts["fallback"],
            "failed": len(failed),
            "ortho_vrt_4083": vrt_4083,
            "elapsed_s": round(time.time() - tm, 1),
        }
        (corridor_dir / f"{code}_{slug}_ortho_meta.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        stats_out.append(rec)
        print(
            f"  DONE {code} {mname} in {rec['elapsed_s']}s | valid={len(valid_paths)}/{len(tile_jobs)} "
            f"(primary={counts['primary']}, fallback={counts['fallback']}, cached={counts['cached']}, fail={len(failed)})"
        )

    if args.rebuild_master_vrt and cfg.get("vrt"):
        vrt_cfg = dict(cfg["vrt"])
        if args.skip_overviews:
            vrt_cfg["build_overviews"] = False
        else:
            # Compact levels for large island-wide coastal cache
            vrt_cfg["overview_levels"] = [4, 8, 16, 32, 64]
        fot.build_cascading_vrt(vrt_cfg)

    print(f"\n=== ORTHO CACHE BATCH COMPLETE in {time.time() - t_all:.1f}s ===")
    tot_t = sum(r["tiles_total"] for r in stats_out)
    tot_f = sum(r["failed"] for r in stats_out)
    print(f"  Total tiles across batch: {tot_t} | failed: {tot_f}")
    return 0 if tot_f == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
