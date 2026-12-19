"""Reusable GRAFCAN WMS orthophoto tile fetcher and COG builder.

Downloads georeferenced 12.5 cm/px tiles on a fixed global metric grid in
EPSG:32628 (required by GRAFCAN OrtoUrb), caches them idempotently for reuse
across QGIS projects and CV training pipelines, falls back automatically to
OrtoExpress for blank tiles outside urban coverage, and assembles a fast
Cloud-Optimized GeoTIFF (COG) in EPSG:4083 for smooth QGIS panning.

Run with OSGeo4W PyQGIS Python:
    C:\\OSGeo4W\\bin\\python-qgis-ltr.bat src/fetch_ortho_tiles.py --aoi el_fraile --config config.yaml
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import math
import os
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()
osr.UseExceptions()


def _parse_scalar(val: str):
    unquoted = val.strip("'\"")
    low = unquoted.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if val.startswith("[") and val.endswith("]"):
        items = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
        return [_parse_scalar(x) for x in items]
    try:
        if unquoted.isdigit() or (unquoted.startswith("-") and unquoted[1:].isdigit()):
            return int(unquoted)
        return float(unquoted)
    except ValueError:
        return unquoted


def _parse_simple_yaml(text: str) -> Dict:
    """Minimal fallback parser for nested dicts, scalars, and '- item' lists if PyYAML is absent."""
    root: Dict = {}
    stack: List[Tuple[int, object, Optional[str]]] = [(-1, root, None)]
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if stripped.startswith("- "):
            item_val = _parse_scalar(stripped[2:].strip())
            parent_obj = stack[-1][1]
            parent_key = stack[-1][2]
            if isinstance(parent_obj, list):
                parent_obj.append(item_val)
            elif isinstance(parent_obj, dict) and parent_key is not None:
                # Convert empty dict placeholder into a list on first '- ' item
                parent_container = stack[-2][1] if len(stack) >= 2 else root
                if isinstance(parent_container, dict) and parent_container.get(parent_key) == {}:
                    new_list: List = [item_val]
                    parent_container[parent_key] = new_list
                    stack[-1] = (stack[-1][0], new_list, parent_key)
                else:
                    parent_obj.setdefault("_items", []).append(item_val)
            continue
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        parent = stack[-1][1]
        if not isinstance(parent, dict):
            continue
        if val == "":
            node: Dict = {}
            parent[key] = node
            stack.append((indent, node, key))
        else:
            parent[key] = _parse_scalar(val)
    return root


def load_config(config_path: str) -> Dict:
    with open(config_path, "r", encoding="utf-8") as fh:
        raw = fh.read()
    try:
        import yaml  # type: ignore

        return yaml.safe_load(raw) or {}
    except ImportError:
        return _parse_simple_yaml(raw)


def make_srs(crs_str: str) -> osr.SpatialReference:
    srs = osr.SpatialReference()
    if crs_str.upper().startswith("EPSG:"):
        srs.ImportFromEPSG(int(crs_str.split(":", 1)[1]))
    else:
        srs.SetFromUserInput(crs_str)
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return srs


def transform_bbox(
    bbox: Tuple[float, float, float, float],
    src_crs: str,
    dst_crs: str,
) -> Tuple[float, float, float, float]:
    if src_crs.upper() == dst_crs.upper():
        return bbox
    ct = osr.CoordinateTransformation(make_srs(src_crs), make_srs(dst_crs))
    xmin, ymin, xmax, ymax = bbox
    corners = [
        ct.TransformPoint(xmin, ymin),
        ct.TransformPoint(xmax, ymin),
        ct.TransformPoint(xmax, ymax),
        ct.TransformPoint(xmin, ymax),
    ]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    return (min(xs), min(ys), max(xs), max(ys))


def build_wms_url(
    base_url: str,
    layer: str,
    wms_crs: str,
    bbox: Tuple[float, float, float, float],
    tile_px: int,
) -> str:
    params = {
        "SERVICE": "WMS",
        "VERSION": "1.1.1",
        "REQUEST": "GetMap",
        "LAYERS": layer,
        "STYLES": "",
        "SRS": wms_crs,
        "BBOX": f"{bbox[0]:.3f},{bbox[1]:.3f},{bbox[2]:.3f},{bbox[3]:.3f}",
        "WIDTH": str(tile_px),
        "HEIGHT": str(tile_px),
        "FORMAT": "image/jpeg",
    }
    return f"{base_url}?{urllib.parse.urlencode(params)}"


def is_valid_cached_tile(path: str) -> bool:
    if not os.path.exists(path) or os.path.getsize(path) < 4096:
        return False
    try:
        ds = gdal.Open(path, gdal.GA_ReadOnly)
        if ds is None or ds.RasterCount < 3:
            return False
        ds = None
        return True
    except Exception:
        return False


def download_jpeg(url: str, timeout_s: int, retries: int) -> np.ndarray:
    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "urban-aerial-police/1.0 (academic GIS)"},
            )
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = resp.read()
            if len(data) < 3 or data[:2] != b"\xff\xd8":
                snippet = data[:200].decode("utf-8", errors="replace").replace("\n", " ")
                raise ValueError(f"Non-JPEG WMS response: {snippet}")
            vsimem = f"/vsimem/wms_{os.getpid()}_{threading.get_ident()}_{time.monotonic_ns()}.jpg"
            gdal.FileFromMemBuffer(vsimem, data)
            try:
                mem_ds = gdal.Open(vsimem, gdal.GA_ReadOnly)
                if mem_ds is None or mem_ds.RasterCount < 3:
                    raise ValueError("GDAL failed to decode JPEG WMS response")
                bands = [mem_ds.GetRasterBand(i).ReadAsArray() for i in (1, 2, 3)]
                mem_ds = None
                return np.stack(bands, axis=-1).astype(np.uint8)
            finally:
                gdal.Unlink(vsimem)
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(1.5 * (2 ** (attempt - 1)))
    raise RuntimeError(f"Failed WMS download after {retries} attempts: {last_err}")


def is_blank_tile(arr: np.ndarray) -> bool:
    # Uniform white/black/solid tiles indicate missing coverage in OrtoUrb.
    std_val = float(arr.std())
    mean_val = float(arr.mean())
    return std_val < 1.5 or mean_val > 252.0


def write_geotiff_atomic(
    out_path: str,
    arr: np.ndarray,
    bbox: Tuple[float, float, float, float],
    gsd_m: float,
    wms_crs: str,
    jpeg_quality: int,
) -> None:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    h, w, _ = arr.shape
    xmin, _, _, ymax = bbox
    tmp_path = f"{out_path}.{os.getpid()}.{threading.get_ident()}.tmp.tif"
    try:
        driver = gdal.GetDriverByName("GTiff")
        ds = driver.Create(
            tmp_path,
            w,
            h,
            3,
            gdal.GDT_Byte,
            options=[
                "TILED=YES",
                "BLOCKXSIZE=256",
                "BLOCKYSIZE=256",
                "COMPRESS=JPEG",
                "PHOTOMETRIC=YCBCR",
                f"JPEG_QUALITY={jpeg_quality}",
            ],
        )
        ds.SetGeoTransform((xmin, gsd_m, 0.0, ymax, 0.0, -gsd_m))
        ds.SetProjection(make_srs(wms_crs).ExportToWkt())
        for b in range(3):
            band = ds.GetRasterBand(b + 1)
            band.WriteArray(arr[:, :, b])
        ds.FlushCache()
        ds = None
        os.replace(tmp_path, out_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def fetch_single_tile(
    tile_bbox: Tuple[float, float, float, float],
    tile_path: str,
    ortho_cfg: Dict,
) -> str:
    if is_valid_cached_tile(tile_path):
        return "cached"

    wms_crs = str(ortho_cfg["wms_crs"])
    tile_px = int(ortho_cfg["tile_px"])
    gsd_m = float(ortho_cfg["gsd_m"])
    timeout_s = int(ortho_cfg.get("timeout_s", 30))
    retries = int(ortho_cfg.get("retries", 3))
    jpeg_quality = int(ortho_cfg.get("jpeg_quality", 90))

    primary_url = build_wms_url(
        str(ortho_cfg["primary_wms"]),
        str(ortho_cfg["primary_layer"]),
        wms_crs,
        tile_bbox,
        tile_px,
    )
    arr = download_jpeg(primary_url, timeout_s=timeout_s, retries=retries)
    status = "primary"

    if is_blank_tile(arr) and ortho_cfg.get("fallback_wms"):
        fb_url = build_wms_url(
            str(ortho_cfg["fallback_wms"]),
            str(ortho_cfg["fallback_layer"]),
            wms_crs,
            tile_bbox,
            tile_px,
        )
        fb_arr = download_jpeg(fb_url, timeout_s=timeout_s, retries=retries)
        if not is_blank_tile(fb_arr):
            arr = fb_arr
            status = "fallback"

    write_geotiff_atomic(tile_path, arr, tile_bbox, gsd_m, wms_crs, jpeg_quality)
    return status


def generate_grid_tiles(
    bbox_wms: Tuple[float, float, float, float],
    tile_m: float,
) -> List[Tuple[float, float, float, float]]:
    xmin, ymin, xmax, ymax = bbox_wms
    gx0 = int(math.floor(xmin / tile_m) * tile_m)
    gy0 = int(math.floor(ymin / tile_m) * tile_m)
    gx1 = int(math.ceil(xmax / tile_m) * tile_m)
    gy1 = int(math.ceil(ymax / tile_m) * tile_m)

    tiles = []
    y = gy0
    while y < gy1:
        x = gx0
        while x < gx1:
            tiles.append((float(x), float(y), float(x + tile_m), float(y + tile_m)))
            x += int(tile_m)
        y += int(tile_m)
    return tiles


def rect_geom(bbox: Tuple[float, float, float, float]) -> ogr.Geometry:
    xmin, ymin, xmax, ymax = bbox
    ring = ogr.Geometry(ogr.wkbLinearRing)
    ring.AddPoint(xmin, ymin)
    ring.AddPoint(xmax, ymin)
    ring.AddPoint(xmax, ymax)
    ring.AddPoint(xmin, ymax)
    ring.AddPoint(xmin, ymin)
    poly = ogr.Geometry(ogr.wkbPolygon)
    poly.AddGeometry(ring)
    return poly


def tiles_from_vector(
    vector_path: str,
    where: Optional[str],
    buffer_m: float,
    wms_crs: str,
    tile_m: float,
) -> List[Tuple[float, float, float, float]]:
    ds = ogr.Open(vector_path)
    if ds is None:
        raise RuntimeError(f"Could not open vector dataset: {vector_path}")
    lyr = ds.GetLayer(0)
    if where:
        lyr.SetAttributeFilter(where)
    src_srs = lyr.GetSpatialRef()
    src_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst_srs = make_srs(wms_crs)
    ct = osr.CoordinateTransformation(src_srs, dst_srs)

    geoms: List[Tuple[Tuple[float, float, float, float], ogr.Geometry]] = []
    all_xmin, all_ymin, all_xmax, all_ymax = float("inf"), float("inf"), float("-inf"), float("-inf")
    for feat in lyr:
        g = feat.GetGeometryRef()
        if g is None:
            continue
        gc = g.Clone()
        gc.Transform(ct)
        if not gc.IsValid():
            gc = gc.MakeValid()
        if buffer_m > 0:
            gc = gc.Buffer(buffer_m)
        env = gc.GetEnvelope()
        all_xmin = min(all_xmin, env[0])
        all_xmax = max(all_xmax, env[1])
        all_ymin = min(all_ymin, env[2])
        all_ymax = max(all_ymax, env[3])
        geoms.append((env, gc))

    if not geoms:
        return []

    candidates = generate_grid_tiles((all_xmin, all_ymin, all_xmax, all_ymax), tile_m)
    kept = []
    for tb in candidates:
        tx0, ty0, tx1, ty1 = tb
        tg = None
        for env, gc in geoms:
            if tx1 < env[0] or tx0 > env[1] or ty1 < env[2] or ty0 > env[3]:
                continue
            if tg is None:
                tg = rect_geom(tb)
            if gc.Intersects(tg):
                kept.append(tb)
                break
    return kept


def assemble_cog(
    tile_paths: List[str],
    out_cog: str,
    clip_bbox_out: Optional[Tuple[float, float, float, float]],
    output_crs: str,
    gsd_m: float,
    jpeg_quality: int,
) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_cog)), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ortho_cog_") as tmpdir:
        src_vrt = os.path.join(tmpdir, "tiles_src.vrt")
        warp_vrt = os.path.join(tmpdir, "tiles_warp.vrt")

        gdal.BuildVRT(src_vrt, tile_paths)
        warp_kwargs: Dict = {
            "format": "VRT",
            "dstSRS": output_crs,
            "xRes": gsd_m,
            "yRes": gsd_m,
            "resampleAlg": "bilinear",
            "targetAlignedPixels": True,
        }
        if clip_bbox_out is not None:
            warp_kwargs["outputBounds"] = clip_bbox_out
            warp_kwargs["outputBoundsSRS"] = output_crs
        gdal.Warp(warp_vrt, src_vrt, **warp_kwargs)

        tmp_cog = f"{out_cog}.tmp.tif"
        try:
            gdal.Translate(
                tmp_cog,
                warp_vrt,
                format="COG",
                creationOptions=[
                    "COMPRESS=JPEG",
                    f"QUALITY={jpeg_quality}",
                    "OVERVIEWS=IGNORE_EXISTING",
                    "NUM_THREADS=ALL_CPUS",
                    "BIGTIFF=IF_SAFER",
                ],
            )
            os.replace(tmp_cog, out_cog)
        finally:
            if os.path.exists(tmp_cog):
                try:
                    os.remove(tmp_cog)
                except OSError:
                    pass


def build_cascading_vrt(vrt_cfg: Dict) -> int:
    """Build an atomic multi-tier cascading GDAL VRT and RGBA-safe external overviews.

    Tiers are ordered lowest priority -> highest priority so GDAL places sharper
    or newer tiles on top (Painter's order) while leaving uncached gaps transparent.
    """
    output_vrt = str(vrt_cfg["output_vrt"])
    resolution = str(vrt_cfg.get("resolution", "highest"))
    add_alpha = bool(vrt_cfg.get("add_alpha", True))
    build_overviews = bool(vrt_cfg.get("build_overviews", True))
    overview_levels = [int(lv) for lv in vrt_cfg.get("overview_levels", [2, 4, 8, 16, 32])]
    cache_tiers = [str(p) for p in vrt_cfg.get("cache_tiers", [])]

    all_tiles: List[str] = []
    print("\n=== Cascading VRT Engine ===")
    for tier_dir in cache_tiers:
        tier_name = os.path.basename(os.path.normpath(tier_dir))
        if not os.path.isdir(tier_dir):
            print(f"  Tier '{tier_name}': 0 tiles (folder not created yet)")
            continue
        tier_tiles = sorted(
            os.path.join(tier_dir, fn)
            for fn in os.listdir(tier_dir)
            if fn.lower().endswith(".tif")
            and not fn.lower().endswith(".tmp.tif")
            and not fn.lower().endswith(".ovr")
        )
        print(f"  Tier '{tier_name}': {len(tier_tiles)} tiles")
        all_tiles.extend(tier_tiles)

    if not all_tiles:
        print("  No cached tiles found across configured tiers; skipping VRT build.")
        return 0

    os.makedirs(os.path.dirname(os.path.abspath(output_vrt)), exist_ok=True)
    tmp_vrt = f"{output_vrt}.tmp.vrt"
    ovr_path = f"{output_vrt}.ovr"
    t0 = time.time()
    try:
        opts = gdal.BuildVRTOptions(resolution=resolution, addAlpha=add_alpha)
        ds = gdal.BuildVRT(tmp_vrt, all_tiles, options=opts)
        if ds is None:
            raise RuntimeError(f"gdal.BuildVRT returned None for {tmp_vrt}")
        ds.FlushCache()
        ds = None
        os.replace(tmp_vrt, output_vrt)
    finally:
        if os.path.exists(tmp_vrt):
            try:
                os.remove(tmp_vrt)
            except OSError:
                pass

    print(f"  VRT updated: {output_vrt} ({len(all_tiles)} tiles, resolution={resolution}, addAlpha={add_alpha})")

    if build_overviews and overview_levels:
        if os.path.exists(ovr_path):
            os.remove(ovr_path)
        t_ov = time.time()
        # Use DEFLATE (never JPEG) on 4-band RGBA VRTs to preserve clean alpha transparency.
        gdal.SetConfigOption("COMPRESS_OVERVIEW", "DEFLATE")
        gdal.SetConfigOption("PREDICTOR_OVERVIEW", "2")
        gdal.SetConfigOption("TILED_OVERVIEW", "YES")
        gdal.SetConfigOption("NUM_THREADS", "ALL_CPUS")
        vrt_ds = gdal.Open(output_vrt, gdal.GA_ReadOnly)
        if vrt_ds is None:
            raise RuntimeError(f"Could not reopen VRT for overviews: {output_vrt}")
        vrt_ds.BuildOverviews("AVERAGE", overview_levels)
        vrt_ds = None
        ovr_mb = os.path.getsize(ovr_path) / (1024 * 1024) if os.path.exists(ovr_path) else 0.0
        print(f"  Overviews ready in {time.time() - t_ov:.1f}s | levels={overview_levels} | .ovr={ovr_mb:.1f} MB")

    print(f"  VRT total time: {time.time() - t0:.1f}s")
    return len(all_tiles)


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch GRAFCAN WMS orthophoto tiles and build a local COG.")
    parser.add_argument("--config", default="config.yaml", help="Path to YAML config file.")
    parser.add_argument("--aoi", help="Named AOI key inside config.yaml.")
    parser.add_argument("--bbox", nargs=4, type=float, metavar=("XMIN", "YMIN", "XMAX", "YMAX"), help="AOI bbox.")
    parser.add_argument("--bbox-crs", default=None, help="CRS of --bbox (defaults to output_crs in config).")
    parser.add_argument("--vector", help="Vector file whose intersecting features define tiles to fetch.")
    parser.add_argument("--where", default=None, help="Optional attribute filter for --vector.")
    parser.add_argument("--buffer", type=float, default=50.0, help="Buffer in meters for --vector mode.")
    parser.add_argument("--out-cog", default=None, help="Output Cloud-Optimized GeoTIFF path.")
    parser.add_argument("--no-cog", action="store_true", help="Only populate tile cache without assembling a COG.")
    parser.add_argument("--no-vrt", action="store_true", help="Skip auto-updating the cascading VRT after downloading.")
    parser.add_argument("--rebuild-vrt-only", action="store_true", help="Rebuild cascading VRT from existing caches and exit.")
    parser.add_argument("--workers", type=int, default=None, help="Override concurrent download threads.")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.rebuild_vrt_only:
        if "vrt" not in cfg:
            parser.error("config.yaml does not contain a 'vrt' section.")
        build_cascading_vrt(cfg["vrt"])
        return 0
    ortho_cfg = dict(cfg["ortho"])
    if args.workers is not None:
        ortho_cfg["workers"] = args.workers

    wms_crs = str(ortho_cfg["wms_crs"])
    output_crs = str(ortho_cfg["output_crs"])
    gsd_m = float(ortho_cfg["gsd_m"])
    tile_px = int(ortho_cfg["tile_px"])
    tile_m = tile_px * gsd_m
    cache_dir = str(ortho_cfg["cache_dir"])
    jpeg_quality = int(ortho_cfg.get("jpeg_quality", 90))
    workers = int(ortho_cfg.get("workers", 4))

    clip_bbox_out: Optional[Tuple[float, float, float, float]] = None
    out_cog = args.out_cog
    base_dir = os.path.dirname(os.path.abspath(args.config))

    if args.aoi:
        aoi_cfg = cfg["aois"][args.aoi]
        aoi_crs = str(aoi_cfg.get("crs", output_crs))
        raw_bbox = tuple(float(v) for v in aoi_cfg["bbox"])
        bbox_wms = transform_bbox(raw_bbox, aoi_crs, wms_crs)
        clip_bbox_out = transform_bbox(raw_bbox, aoi_crs, output_crs)
        tiles = generate_grid_tiles(bbox_wms, tile_m)
        if out_cog is None and aoi_cfg.get("output_cog"):
            cog_name = str(aoi_cfg["output_cog"])
            out_cog = cog_name if os.path.isabs(cog_name) else os.path.join(base_dir, cog_name)
    elif args.bbox:
        bbox_crs = args.bbox_crs or output_crs
        raw_bbox = tuple(float(v) for v in args.bbox)
        bbox_wms = transform_bbox(raw_bbox, bbox_crs, wms_crs)
        clip_bbox_out = transform_bbox(raw_bbox, bbox_crs, output_crs)
        tiles = generate_grid_tiles(bbox_wms, tile_m)
    elif args.vector:
        tiles = tiles_from_vector(args.vector, args.where, args.buffer, wms_crs, tile_m)
    else:
        parser.error("Specify one of --aoi, --bbox, or --vector.")

    if not tiles:
        print("No tiles intersect the requested AOI.")
        return 1

    os.makedirs(cache_dir, exist_ok=True)
    tile_jobs = []
    for tb in tiles:
        name = f"E{int(tb[0])}_N{int(tb[1])}.tif"
        tile_jobs.append((tb, os.path.join(cache_dir, name)))

    print(f"AOI tiles: {len(tile_jobs)} ({tile_m:.0f} m x {tile_m:.0f} m @ {gsd_m} m/px)")
    print(f"Cache dir: {cache_dir}")
    print(f"Workers: {workers} | Primary: {ortho_cfg['primary_layer']} | Fallback: {ortho_cfg.get('fallback_layer')}")

    t0 = time.time()
    counts = {"cached": 0, "primary": 0, "fallback": 0}
    failed = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {ex.submit(fetch_single_tile, tb, tp, ortho_cfg): (tb, tp) for tb, tp in tile_jobs}
        done = 0
        for fut in as_completed(fut_map):
            tb, tp = fut_map[fut]
            done += 1
            try:
                status = fut.result()
                counts[status] += 1
            except Exception as exc:
                failed.append((tp, str(exc)))
                print(f"  ERROR {os.path.basename(tp)}: {exc}")
            if done % 10 == 0 or done == len(tile_jobs):
                print(f"  Progress: {done}/{len(tile_jobs)} (cached={counts['cached']}, primary={counts['primary']}, fallback={counts['fallback']})")

    dl_sec = time.time() - t0
    print(f"Tile phase finished in {dl_sec:.1f}s | cached={counts['cached']} primary={counts['primary']} fallback={counts['fallback']} failed={len(failed)}")

    if failed:
        print("Aborting COG assembly because some tiles failed.")
        return 2

    if not args.no_cog and out_cog:
        t1 = time.time()
        print(f"Assembling COG ({output_crs}): {out_cog} ...")
        tile_paths = [tp for _, tp in tile_jobs]
        assemble_cog(tile_paths, out_cog, clip_bbox_out, output_crs, gsd_m, jpeg_quality)
        cog_mb = os.path.getsize(out_cog) / (1024 * 1024)
        print(f"COG ready in {time.time() - t1:.1f}s | size={cog_mb:.1f} MB | total={time.time() - t0:.1f}s")

    if not args.no_vrt and cfg.get("vrt"):
        build_cascading_vrt(cfg["vrt"])

    return 0


if __name__ == "__main__":
    sys.exit(main())
