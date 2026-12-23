"""Deterministic ENP-44 Audit, 3D Oblique Renders & Individual Building Dossiers.

Covers strictly the 44 Stage 0 Catastro buildings inside Tenerife Protected
Natural Areas (EENNPP) from SouthTenerife_Coast_Stage0_Audit.gpkg.

Sources (100% deterministic, zero VLM calls):
  1. Local Stage 0 / Stage 0b AgriPool / Stage 3 ENP GeoPackages
  2. Local INSPIRE BuildingPart GMLs (per-wing floor counts for 3D extrusion)
  3. Local GRAFCAN 0.125 m/px orthophoto VRT + AWS Terrarium z=14 DEM tiles
  4. Spanish Catastro OVC Consulta_DNPRC (official use, year, lcons units)
  5. Gobierno de Canarias Viviendas Vacacionales Registry CSV (datos.canarias.es)
  6. Google Maps Places API (New) searchNearby (MAPS_DEMO_KEY; stops on 400/403/429)

Never prints, logs, or writes MAPS_DEMO_KEY.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request
import winreg

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import pyvista as pv
import rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter
from shapely.geometry import Point, Polygon
from shapely.validation import make_valid

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from gmp_probe_refcat import (  # noqa: E402
    SOLUTION_HEADER,
    USER_AGENT,
    _get_maps_key,
    _haversine_m,
    _http_json,
    _scrub_secret,
    fetch_catastro_ovc,
)


GIS_ROOT = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data")
MASTER_VRT = GIS_ROOT / "ortho_cache" / "grafcan_cascading_cache.vrt"
VV_CSV_URL = (
    "https://datos.canarias.es/catalogos/general/dataset/"
    "9f4355a2-d086-4384-ba72-d8c99aa2d544/resource/"
    "8ff8cc43-c00b-4513-8f42-a5b961c579e1/download/"
    "establecimientos-extrahoteleros-de-tipologia-vivienda-vacacional-inscritos-en-el-registro-genera.csv"
)
BUILDINGPART_GMLS = {
    "38001": GIS_ROOT / "tenerife_coast" / "38001_adeje" / "catastro" / "bu_gml" / "A.ES.SDGC.BU.38001.buildingpart.gml",
    "38005": GIS_ROOT / "tenerife_coast" / "38005_arico" / "catastro" / "bu_gml" / "A.ES.SDGC.BU.38005.buildingpart.gml",
    "38006": GIS_ROOT / "Arona" / "Catastro" / "raw" / "A.ES.SDGC.BU.38006.buildingpart.gml",
    "38017": GIS_ROOT / "tenerife_coast" / "38017_granadilla_de_abona" / "catastro" / "bu_gml" / "A.ES.SDGC.BU.38017.buildingpart.gml",
}


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def latlon_to_terrarium_xy(lat: float, lon: float, z: int = 14) -> Tuple[float, float]:
    n = 2 ** z
    xt = (lon + 180.0) / 360.0 * n
    yt = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n
    return xt, yt


def load_terrarium_tile(tx: int, ty: int, z: int, dem_cache: Path) -> np.ndarray:
    dem_cache.mkdir(parents=True, exist_ok=True)
    tp = dem_cache / f"terrarium_{z}_{tx}_{ty}.png"
    if not tp.exists() or tp.stat().st_size < 1000:
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{tx}/{ty}.png"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        raw = urllib.request.urlopen(req, timeout=20).read()
        tp.write_bytes(raw)
    arr = np.asarray(Image.open(tp).convert("RGB"), dtype=np.float32)
    return (arr[:, :, 0] * 256.0 + arr[:, :, 1] + arr[:, :, 2] / 256.0) - 32768.0


def sample_dem_grid(
    xx_32628: np.ndarray,
    yy_32628: np.ndarray,
    dem_cache: Path,
    z: int = 14,
) -> np.ndarray:
    # Convert 4 corners + center (actually full grid cheaply via linear/pyproj) to EPSG:4326
    from pyproj import Transformer

    tf = Transformer.from_crs("EPSG:32628", "EPSG:4326", always_xy=True)
    lons, lats = tf.transform(xx_32628, yy_32628)
    n = 2 ** z
    xt = (lons + 180.0) / 360.0 * n
    lat_r = np.radians(lats)
    yt = (1.0 - np.log(np.tan(lat_r) + 1.0 / np.cos(lat_r)) / math.pi) / 2.0 * n

    tx_min, tx_max = int(np.floor(xt.min())), int(np.floor(xt.max()))
    ty_min, ty_max = int(np.floor(yt.min())), int(np.floor(yt.max()))

    tiles: Dict[Tuple[int, int], np.ndarray] = {}
    for tx in range(tx_min, tx_max + 1):
        for ty in range(ty_min, ty_max + 1):
            tiles[(tx, ty)] = load_terrarium_tile(tx, ty, z, dem_cache)

    # Assemble mosaic for needed tiles (usually 1x1 or 2x2)
    mh = (ty_max - ty_min + 1) * 256
    mw = (tx_max - tx_min + 1) * 256
    mosaic = np.zeros((mh, mw), dtype=np.float32)
    for (tx, ty), tarr in tiles.items():
        r0 = (ty - ty_min) * 256
        c0 = (tx - tx_min) * 256
        mosaic[r0 : r0 + 256, c0 : c0 + 256] = tarr

    # Bilinear interpolation in mosaic pixel coordinates
    px = (xt - tx_min) * 256.0 - 0.5
    py = (yt - ty_min) * 256.0 - 0.5
    px = np.clip(px, 0.0, mw - 1.001)
    py = np.clip(py, 0.0, mh - 1.001)
    x0 = np.floor(px).astype(np.int32)
    y0 = np.floor(py).astype(np.int32)
    fx = px - x0
    fy = py - y0
    z00 = mosaic[y0, x0]
    z10 = mosaic[y0, x0 + 1]
    z01 = mosaic[y0 + 1, x0]
    z11 = mosaic[y0 + 1, x0 + 1]
    zz = (z00 * (1 - fx) + z10 * fx) * (1 - fy) + (z01 * (1 - fx) + z11 * fx) * fy
    return gaussian_filter(zz, sigma=1.8).astype(np.float32)


def _iter_polygons(geom) -> List[Polygon]:
    if geom is None or geom.is_empty:
        return []
    g = make_valid(geom)
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        out = []
        for sub in g.geoms:
            out.extend(_iter_polygons(sub))
        return out
    return []


def _extrude_prism_walls(poly: Polygon, z_bot: float, z_top: float) -> Tuple[pv.PolyData, pv.PolyData]:
    coords = list(poly.exterior.coords)[:-1]
    n = len(coords)
    pts = []
    for x, y in coords:
        pts.append([x, y, z_bot])
    for x, y in coords:
        pts.append([x, y, z_top])
    pts_arr = np.asarray(pts, dtype=np.float64)

    wall_faces = []
    edge_lines = []
    for i in range(n):
        j = (i + 1) % n
        # Quad face (4 vertices: bot_i, bot_j, top_j, top_i)
        wall_faces.extend([4, i, j, n + j, n + i])
        # Roof perimeter edge
        edge_lines.extend([2, n + i, n + j])
        # Base edge
        edge_lines.extend([2, i, j])
        # Vertical corner edge
        edge_lines.extend([2, i, n + i])

    walls = pv.PolyData(pts_arr, faces=np.asarray(wall_faces, dtype=np.int64))
    edges = pv.PolyData(pts_arr, lines=np.asarray(edge_lines, dtype=np.int64))
    return walls, edges


def draw_compass_rose(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    radius: int,
    look_az_deg: float,
) -> None:
    """Draw a high-contrast oriented compass rose pointing toward true North."""
    # Screen unit vector for North (+x right, -y up) given camera horizontal look azimuth
    rad = math.radians(look_az_deg)
    nx, ny = -math.sin(rad), -math.cos(rad)
    # Screen unit vector for East (90 deg clockwise from North on ground plane viewed from above)
    ex, ey = math.cos(rad), -math.sin(rad)

    draw.ellipse(
        (cx - radius - 4, cy - radius - 4, cx + radius + 4, cy + radius + 4),
        fill=(15, 23, 42),
        outline=(203, 213, 225),
        width=2,
    )
    # Crosshairs for E/W/S
    for dx, dy in ((ex, ey), (-ex, -ey), (-nx, -ny)):
        draw.line(
            (cx, cy, cx + dx * (radius * 0.72), cy + dy * (radius * 0.72)),
            fill=(148, 163, 184),
            width=2,
        )
    # Bold red North arrow triangle
    tip_x, tip_y = cx + nx * (radius * 0.78), cy + ny * (radius * 0.78)
    perp_x, perp_y = -ny * 5.5, nx * 5.5
    draw.polygon(
        [
            (tip_x, tip_y),
            (cx - nx * 4 + perp_x, cy - ny * 4 + perp_y),
            (cx - nx * 4 - perp_x, cy - ny * 4 - perp_y),
        ],
        fill=(239, 68, 68),
    )
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(255, 255, 255))
    # Crisp N label just past arrow tip
    lx = int(round(cx + nx * (radius * 1.0) - 5))
    ly = int(round(cy + ny * (radius * 1.0) - 7))
    draw.text((lx, ly), "N", fill=(255, 255, 255), font=get_font(12))


def render_3d_card(
    vrt_src: rasterio.DatasetReader,
    cx: float,
    cy: float,
    parts: List[Tuple[Polygon, int]],
    pool_polys: List[Polygon],
    ext_polys: List[Polygon],
    dem_cache: Path,
    out_jpg: Path,
    banner_line1: str,
    banner_line2: str,
    half_m: float = 115.0,
    cam_azimuth_deg: float = 180.0,
    cam_dist_m: float = 250.0,
    cam_elev_deg: float = 36.0,
    view_angle: float = 20.0,
    legend_lines: Optional[Tuple[str, str]] = None,
) -> bool:
    pv.OFF_SCREEN = True
    xmin, xmax = cx - half_m, cx + half_m
    ymin, ymax = cy - half_m, cy + half_m
    cb = vrt_src.bounds
    if xmin < cb.left or xmax > cb.right or ymin < cb.bottom or ymax > cb.top:
        xmin = max(cb.left, xmin)
        xmax = min(cb.right, xmax)
        ymin = max(cb.bottom, ymin)
        ymax = min(cb.top, ymax)

    win = from_bounds(xmin, ymin, xmax, ymax, transform=vrt_src.transform).round_offsets().round_lengths()
    rgb_raw = vrt_src.read([1, 2, 3], window=win)
    if rgb_raw.size == 0 or rgb_raw.max() == 0:
        return False
    rgb = np.transpose(rgb_raw, (1, 2, 0))
    # Resize texture to crisp 1024x1024
    tex_img = Image.fromarray(rgb, mode="RGB").resize((1024, 1024), Image.Resampling.BILINEAR)
    tex_arr = np.asarray(tex_img, dtype=np.uint8)

    n_grid = 141
    xs = np.linspace(xmin, xmax, n_grid)
    ys = np.linspace(ymin, ymax, n_grid)
    xx, yy = np.meshgrid(xs, ys, indexing="xy")
    zz = sample_dem_grid(xx, yy, dem_cache, z=14)
    z_center = float(zz[n_grid // 2, n_grid // 2])
    # Shift coordinates locally around (cx, cy, z_center) for float32 OpenGL precision
    xx_loc = xx - cx
    yy_loc = yy - cy
    zz_loc = zz - z_center

    grid = pv.StructuredGrid(xx_loc, yy_loc, zz_loc)
    pts = grid.points
    # Explicit UV mapping immune to Fortran/C ordering:
    # u=0 West -> u=1 East; v=0 South (bottom row of image) -> v=1 North (top row)
    u = np.clip((pts[:, 0] - (xmin - cx)) / max(xmax - xmin, 1e-6), 0.0, 1.0)
    v = np.clip((pts[:, 1] - (ymin - cy)) / max(ymax - ymin, 1e-6), 0.0, 1.0)
    grid.active_texture_coordinates = np.column_stack([u, v])
    tex = pv.numpy_to_texture(tex_arr)

    def _sample_z_local(x_w: float, y_w: float) -> float:
        ix = int(np.clip(round((x_w - xmin) / max(xmax - xmin, 1e-6) * (n_grid - 1)), 0, n_grid - 1))
        iy = int(np.clip(round((y_w - ymin) / max(ymax - ymin, 1e-6) * (n_grid - 1)), 0, n_grid - 1))
        return float(zz_loc[iy, ix])

    plotter = pv.Plotter(off_screen=True, window_size=(960, 560))
    plotter.set_background("#cbd5e1", top="#0f172a")
    plotter.add_mesh(grid, texture=tex, lighting=False, show_edges=False)

    # Extrude Catastro BuildingParts (1.0x true architectural scale)
    for pg, floors in parts:
        coords = list(pg.exterior.coords)[:-1]
        if len(coords) < 3:
            continue
        zs = [_sample_z_local(x, y) for x, y in coords]
        z_bot = min(zs) - 0.8
        if floors == 0:
            z_top = max(zs) + 0.5
            wall_col, edge_col = "#06b6d4", "#22d3ee"
        else:
            h_m = max(1, int(floors)) * 3.2
            z_top = max(zs) + h_m
            wall_col, edge_col = "#ef4444", "#fca5a5"
        pg_loc = Polygon([(x - cx, y - cy) for x, y in coords])
        walls, edges = _extrude_prism_walls(pg_loc, z_bot, z_top)
        plotter.add_mesh(walls, color=wall_col, opacity=0.30, smooth_shading=False)
        plotter.add_mesh(edges, color=edge_col, line_width=2.6)

    # Overlay nearby HSV swimming pools in cyan
    for pg in pool_polys:
        coords = list(pg.exterior.coords)
        if len(coords) < 4:
            continue
        lpts = np.asarray([[x - cx, y - cy, _sample_z_local(x, y) + 0.35] for x, y in coords], dtype=np.float64)
        pl = pv.lines_from_points(lpts, close=False)
        plotter.add_mesh(pl, color="#06b6d4", line_width=3.2)

    # Overlay any unmapped Stage 2/3 extension polygon on the same parcel in amber
    for pg in ext_polys:
        coords = list(pg.exterior.coords)
        if len(coords) < 4:
            continue
        lpts = np.asarray([[x - cx, y - cy, _sample_z_local(x, y) + 0.55] for x, y in coords], dtype=np.float64)
        pl = pv.lines_from_points(lpts, close=False)
        plotter.add_mesh(pl, color="#f59e0b", line_width=2.8)

    # Upright telephoto oblique camera from specified azimuth (deg CW from North)
    az_rad = math.radians(cam_azimuth_deg)
    el_rad = math.radians(cam_elev_deg)
    horiz = cam_dist_m * math.cos(el_rad)
    cam_x = horiz * math.sin(az_rad)
    cam_y = horiz * math.cos(az_rad)
    cam_z = 2.0 + cam_dist_m * math.sin(el_rad)
    plotter.camera_position = [
        (cam_x, cam_y, cam_z),
        (0.0, 0.0, 2.0),
        (0.0, 0.0, 1.0),
    ]
    plotter.camera.view_angle = view_angle

    # Render directly to numpy array and add crisp PIL banner header + oriented compass rose
    img_arr = plotter.screenshot(return_img=True)
    plotter.close()

    frame = Image.fromarray(img_arr, mode="RGB")
    banner_h = 56
    canvas = Image.new("RGB", (frame.width, frame.height + banner_h), color=(15, 23, 42))
    canvas.paste(frame, (0, banner_h))
    draw = ImageDraw.Draw(canvas)
    f1 = get_font(16)
    f2 = get_font(12)
    draw.text((14, 9), banner_line1, fill=(255, 255, 255), font=f1)
    draw.text((14, 32), banner_line2, fill=(148, 163, 184), font=f2)
    leg1, leg2 = legend_lines or ("Red=Catastro 3D  Cyan=Pool", "Amber=Unmapped ext.  1x scale")
    draw.rectangle((frame.width - 265, 10, frame.width - 12, 46), fill=(30, 41, 59))
    draw.text((frame.width - 256, 14), leg1, fill=(248, 250, 252), font=f2)
    draw.text((frame.width - 256, 29), leg2, fill=(253, 224, 71), font=f2)

    # Oriented compass rose in top-right corner of the 3D scene
    look_az = (cam_azimuth_deg + 180.0) % 360.0
    draw_compass_rose(draw, frame.width - 52, banner_h + 52, 28, look_az)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=88)
    return True


def load_canarias_vv_tenerife(cache_csv: Path) -> gpd.GeoDataFrame:
    if not cache_csv.exists() or cache_csv.stat().st_size < 10000:
        print("Downloading official Gobierno de Canarias Viviendas Vacacionales CSV ...")
        req = urllib.request.Request(VV_CSV_URL, headers={"User-Agent": USER_AGENT})
        cache_csv.write_bytes(urllib.request.urlopen(req, timeout=45).read())
    df = pd.read_csv(cache_csv, sep=";", encoding="utf-8", low_memory=False)
    df = df[df["direccion_isla_nombre"].fillna("").str.upper().str.contains("TENERIFE")].copy()
    df["latitud"] = pd.to_numeric(df["latitud"].astype(str).str.replace(",", "."), errors="coerce")
    df["longitud"] = pd.to_numeric(df["longitud"].astype(str).str.replace(",", "."), errors="coerce")
    df = df.dropna(subset=["latitud", "longitud"]).copy()
    gdf = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["longitud"], df["latitud"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:4083")
    print(f"Loaded official Canarias VV registry (Tenerife): {len(gdf)} licensed units")
    return gdf


def load_enp_building_parts(refs_by_muni: Dict[str, set]) -> Dict[str, List[Tuple[Polygon, int]]]:
    os.environ["GML_DOWNLOAD_WFS_SCHEMA"] = "NO"
    os.environ["GML_SKIP_RESOLVE_ELEMS"] = "ALL"
    parts_map: Dict[str, List[Tuple[Polygon, int]]] = {}
    for code, refs in refs_by_muni.items():
        gml_p = BUILDINGPART_GMLS.get(code)
        if not gml_p or not gml_p.exists():
            continue
        bp = gpd.read_file(gml_p, layer="BuildingPart").to_crs("EPSG:32628")
        bp["_rc"] = bp["localId"].astype(str).str.split("_").str[0]
        sub = bp[bp["_rc"].isin(refs)]
        for _, r in sub.iterrows():
            rc = r["_rc"]
            fl_raw = pd.to_numeric(r.get("numberOfFloorsAboveGround"), errors="coerce")
            fl = 1 if pd.isna(fl_raw) else int(fl_raw)
            for pg in _iter_polygons(r.geometry):
                parts_map.setdefault(rc, []).append((pg, fl))
    print(f"Loaded BuildingPart footprints for {len(parts_map)} / {sum(len(v) for v in refs_by_muni.values())} ENP REFCATs")
    return parts_map


def main() -> int:
    parser = argparse.ArgumentParser(description="Build ENP-44 deterministic report and 44 separate 3D dossiers.")
    parser.add_argument("--corridor-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    parser.add_argument("--limit", type=int, default=0, help="If >0, process only N priority REFCATs (smoke test).")
    parser.add_argument("--skip-places", action="store_true")
    parser.add_argument("--rebuild-3d", action="store_true")
    args = parser.parse_args()

    t0 = time.time()
    cdir = Path(args.corridor_dir)
    out_dir = cdir / "enp_44_dossiers"
    img_dir = out_dir / "img_3d"
    dem_cache = out_dir / "dem_cache"
    out_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)

    cache_json = out_dir / "enp44_enrichment_cache.json"
    cache: Dict[str, Dict] = json.loads(cache_json.read_text(encoding="utf-8")) if cache_json.exists() else {}

    # 1. Load the 44 Stage 0 Catastro buildings inside ENPs
    s0 = gpd.read_file(cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg", layer="sr_buildings_flagged")
    enp = s0[s0["enp_name"].fillna("") != ""].copy().reset_index(drop=True)
    # Prioritize 38001A00400128 and 38001A01100074 first for smoke tests
    prio = {"38001A00400128": 0, "38001A01100074": 1, "38001A00400123": 2}
    enp["_prio"] = enp["reference"].astype(str).map(lambda r: prio.get(r, 9))
    enp = enp.sort_values(["_prio", "enp_name", "area_m2"], ascending=[True, True, False]).drop(columns=["_prio"]).reset_index(drop=True)
    if args.limit and args.limit > 0:
        enp = enp.head(args.limit).copy().reset_index(drop=True)
    print(f"=== ENP-44 Deterministic Dossiers | selected={len(enp)} ===")

    # 2. Load AgriPool hits & pools + Stage 3 unmapped extensions
    ap_blds = gpd.read_file(cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg", layer="agri_with_pool_25m")
    ap_by_ref = {str(r["reference"]): r for _, r in ap_blds.iterrows()}
    ap_pools_32628 = gpd.read_file(cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg", layer="agri_nearby_pools").to_crs("EPSG:32628")

    s3_enp_32628 = gpd.read_file(cdir / "SouthTenerife_Coast_Stage3_VLM.gpkg", layer="vlm_gemini_enp_p90").to_crs("EPSG:32628")

    # 3. Load official Canarias VV registry (Tenerife)
    vv_gdf = load_canarias_vv_tenerife(out_dir / "canarias_vv_registry.csv")

    # 4. Load BuildingParts in EPSG:32628 for exact 3D storey heights
    refs_by_muni: Dict[str, set] = {}
    for _, r in enp.iterrows():
        refs_by_muni.setdefault(str(r["codmun"]), set()).add(str(r["reference"]))
    parts_map = load_enp_building_parts(refs_by_muni)

    # 5. Google Maps key (never printed!)
    maps_key = "" if args.skip_places else _get_maps_key()
    places_halted = False
    if not args.skip_places and not maps_key:
        print("WARN: MAPS_DEMO_KEY not found; skipping Places API calls.")
        places_halted = True

    enp_32628 = enp.to_crs("EPSG:32628")
    enp_wgs = enp.geometry.centroid.to_crs("EPSG:4326")

    records = []
    vrt_src = rasterio.open(str(MASTER_VRT))
    try:
        for i, row in enp.iterrows():
            ref = str(row["reference"]).strip()
            muni = str(row["municipio"])
            enp_name = str(row["enp_name"])
            enp_cat = str(row["enp_cat"])
            zone = str(row.get("ETIQUETA") or "SR")
            s0_use = str(row.get("currentUse") or "")
            yr_raw = row.get("construction_year")
            yr = int(yr_raw) if pd.notna(yr_raw) else None
            era = str(row.get("era_band") or "unknown")
            area_m2 = float(row.get("area_m2") or 0.0)
            off_area = float(row["official_area_m2"]) if pd.notna(row.get("official_area_m2")) else None

            lat = float(enp_wgs.iloc[i].y)
            lon = float(enp_wgs.iloc[i].x)
            geom_4083 = row.geometry
            geom_32628 = enp_32628.geometry.iloc[i]
            cent_32628 = geom_32628.centroid

            # AgriPool info
            ap_row = ap_by_ref.get(ref)
            max_pool_m2 = float(ap_row["max_pool_m2"]) if ap_row is not None else 0.0
            pool_cls = str(ap_row["pool_size_class"]) if ap_row is not None else ""

            # Official VV registry matches within 150 m
            vv_buf = geom_4083.buffer(150.0)
            vv_hits_df = vv_gdf[vv_gdf.geometry.intersects(vv_buf)].copy()
            vv_matches = []
            if len(vv_hits_df):
                vv_hits_df["_d"] = vv_hits_df.geometry.distance(geom_4083)
                vv_hits_df = vv_hits_df.sort_values("_d").head(5)
                for _, vr in vv_hits_df.iterrows():
                    vv_matches.append(
                        {
                            "id": str(vr.get("establecimiento_id") or ""),
                            "name": str(vr.get("establecimiento_nombre_comercial") or "").strip(),
                            "plazas": str(vr.get("plazas") or ""),
                            "address": str(vr.get("direccion") or "").strip(),
                            "dist_m": round(float(vr["_d"]), 1),
                        }
                    )

            # Linked Stage 3 unmapped detections sharing parcel_rc == ref
            ext_sub = s3_enp_32628[s3_enp_32628["parcel_rc"].astype(str) == ref]
            ext_polys = []
            ext_info = []
            for _, er in ext_sub.iterrows():
                ext_polys.extend(_iter_polygons(er.geometry))
                ext_info.append(
                    {
                        "gid": int(er["global_det_id"]),
                        "vlm_class": str(er.get("vlm_class") or ""),
                        "area_m2": round(float(er.get("area_m2") or 0.0), 1),
                        "reason_es": str(er.get("reason_es") or ""),
                    }
                )

            # Cached OVC + Places
            ent = cache.get(ref, {})
            changed = False

            if "ovc" not in ent:
                ent["ovc"] = fetch_catastro_ovc(ref)
                changed = True
                time.sleep(0.15)
            ovc = ent["ovc"]

            if not args.skip_places and not places_halted and "places" not in ent:
                p_url = "https://places.googleapis.com/v1/places:searchNearby"
                p_hdrs = {
                    "Content-Type": "application/json",
                    "X-Goog-Api-Key": maps_key,
                    "X-Goog-FieldMask": "places.id,places.displayName,places.primaryType,places.types,places.formattedAddress,places.businessStatus,places.googleMapsUri,places.location",
                    "X-Goog-Maps-Solution-ID": SOLUTION_HEADER,
                }
                p_body = {
                    "maxResultCount": 10,
                    "locationRestriction": {"circle": {"center": {"latitude": lat, "longitude": lon}, "radius": 200.0}},
                }
                p_status, p_data = _http_json(p_url, method="POST", headers=p_hdrs, body_obj=p_body, secret=maps_key)
                if p_status in (400, 403, 429):
                    print(f"  HALT Places API on HTTP {p_status} at {ref} (no retries).")
                    ent["places"] = {
                        "http_status": p_status,
                        "items": [],
                        "error": _scrub_secret(json.dumps(p_data.get("error", p_data), ensure_ascii=False)[:300], maps_key),
                    }
                    places_halted = True
                elif p_status == 200:
                    p_items = []
                    for pl in p_data.get("places") or []:
                        loc = pl.get("location") or {}
                        plat, plon = loc.get("latitude"), loc.get("longitude")
                        dm = round(_haversine_m(lat, lon, plat, plon), 1) if (plat is not None and plon is not None) else None
                        p_items.append(
                            {
                                "name": (pl.get("displayName") or {}).get("text", ""),
                                "primary_type": pl.get("primaryType", ""),
                                "types": pl.get("types", []),
                                "status": pl.get("businessStatus", ""),
                                "address": pl.get("formattedAddress", ""),
                                "dist_m": dm,
                                "uri": pl.get("googleMapsUri", ""),
                            }
                        )
                    p_items.sort(key=lambda x: x["dist_m"] if x["dist_m"] is not None else 99999)
                    ent["places"] = {"http_status": 200, "items": p_items, "error": ""}
                else:
                    ent["places"] = {"http_status": p_status, "items": [], "error": str(p_data)[:200]}
                changed = True
                time.sleep(0.1)

            if changed:
                cache[ref] = ent
                cache_json.write_text(_scrub_secret(json.dumps(cache, ensure_ascii=False, indent=2), maps_key), encoding="utf-8")

            # Parse OVC residential / pool breakdown
            lcons = ovc.get("lcons") or []
            ovc_viv_m2 = sum(float(u["area_m2"]) for u in lcons if "VIVIENDA" in str(u.get("lcd", "")).upper() and str(u.get("area_m2", "")).isdigit())
            ovc_pool_m2 = sum(float(u["area_m2"]) for u in lcons if "DEPORTIVO" in str(u.get("lcd", "")).upper() and str(u.get("area_m2", "")).isdigit())
            ovc_agr_m2 = sum(float(u["area_m2"]) for u in lcons if "AGR" in str(u.get("lcd", "")).upper() and str(u.get("area_m2", "")).isdigit())
            has_hidden_viv = (s0_use == "2_agriculture" and ovc_viv_m2 > 0)

            places_obj = ent.get("places") or {"http_status": None, "items": [], "error": ""}
            lodging_hits = [
                pl for pl in places_obj.get("items", [])
                if any(t in ("lodging", "hotel", "vacation_rental", "bed_and_breakfast", "campground", "guest_house", "resort_hotel") for t in ([pl.get("primary_type", "")] + list(pl.get("types") or [])))
                or any(k in str(pl.get("name", "")).lower() for k in ("vrbo", "airbnb", "booking", "villa", "casa rural", "finca", "apartamento", "suite"))
            ]

            # 3D render
            parts = parts_map.get(ref)
            if not parts:
                parts = [(pg, 1) for pg in _iter_polygons(geom_32628)]
            p_sub = ap_pools_32628[ap_pools_32628.geometry.intersects(geom_32628.buffer(40.0))]
            pool_polys = []
            for pg in p_sub.geometry:
                pool_polys.extend(_iter_polygons(pg))

            img_path = img_dir / f"{ref}_3d.jpg"
            yr_txt = str(yr) if yr else "unknown"
            line1 = f"{ref}  |  {enp_name} ({muni})  |  Built {yr_txt} ({era})"
            line2 = (
                f"INSPIRE: {s0_use or '-'} | OVC: {ovc.get('use') or '-'} "
                f"(Viv {ovc_viv_m2:.0f} m2, Pool {ovc_pool_m2:.0f} m2) | "
                f"HSV Pool: {max_pool_m2:.1f} m2 | VV: {len(vv_matches)} | Lodging: {len(lodging_hits)}"
            )
            if args.rebuild_3d or not img_path.exists():
                ok3d = render_3d_card(
                    vrt_src,
                    cent_32628.x,
                    cent_32628.y,
                    parts,
                    pool_polys,
                    ext_polys,
                    dem_cache,
                    img_path,
                    line1,
                    line2,
                )
            else:
                ok3d = True

            # Deep links
            gmaps_u = f"https://maps.google.com/?q={lat:.6f},{lon:.6f}&t=k&z=19"
            ge3d_u = f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},150a,280d,35y,0h,45t,0r"
            idecan_u = f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={lat:.6f}&lng={lon:.6f}&zoom=19&mklat={lat:.6f}&mklng={lon:.6f}"
            cat_u = f"https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat={urllib.parse.quote(ref)}"

            # Write individual Markdown dossier
            doc_path = out_dir / f"{ref}.md"
            md = [
                f"# ENP Building Dossier: `{ref}`",
                "",
                f"**{enp_name}** ({enp_cat}) | **{muni}** | Zone: `{zone}` | Built: **`{yr_txt}`** (`{era}`)",
                "",
                f"[Google Maps]({gmaps_u}) | [Google Earth 3D]({ge3d_u}) | [IDECanarias]({idecan_u}) | [Catastro]({cat_u}) | [Back to ENP-44 Master Report](../ENP_44_Master_Report.md)",
                "",
                f"![3D Oblique View of {ref}](img_3d/{ref}_3d.jpg)",
                "",
                "## 1. Catastro Summary (INSPIRE vs. OVC)",
                f"- **Address:** {ovc.get('address') or '-'}",
                f"- **INSPIRE `currentUse`:** `{s0_use or '-'}` | **Footprint area:** `{area_m2:.1f} m2` | **Official built:** `{off_area if off_area is not None else ovc.get('built_total_m2', '-')} m2` | **Parcel:** `{ovc.get('parcel_area_m2') or '-'} m2`",
                f"- **OVC dominant use:** **`{ovc.get('use') or '-'}`** | **OVC year:** **`{ovc.get('construction_year') or '-'}`**",
                f"- **OVC unit sums:** `VIVIENDA`: **`{ovc_viv_m2:.0f} m2`** | `DEPORTIVO` (pool): **`{ovc_pool_m2:.0f} m2`** | `AGRARIO`: **`{ovc_agr_m2:.0f} m2`**",
            ]
            if has_hidden_viv:
                md.append("- **Flag:** **`DISCREPANCY`** — INSPIRE declares `2_agriculture` while OVC taxes residential `VIVIENDA` units.")
            md.extend([
                "",
                "| Unit (`lcd`) | Floor (`pt`) | Door | Area (m2) | Typology |",
                "| :--- | :--- | :--- | ---: | :--- |",
            ])
            for u in lcons:
                md.append(f"| `{u['lcd']}` | `{u['floor']}` | `{u['door']}` | {u['area_m2']} | {u['typology']} |")
            if not lcons:
                md.append("| - | - | - | - | No unit breakdown returned |")

            md.extend([
                "",
                "## 2. Deterministic Pool & Extension Cross-Check",
                f"- **CPU HSV Pool Scan (`25 m` ring):** **`{max_pool_m2:.1f} m2`** (`{pool_cls or 'none'}`)",
                f"- **Stage 2/3 Unmapped Extensions on Same RC:** `{len(ext_info)}`",
            ])
            for ex in ext_info:
                md.append(f"  - `GID {ex['gid']}` (`{ex['area_m2']} m2`, `{ex['vlm_class']}`): {ex['reason_es']}")

            md.extend([
                "",
                "## 3. Tourist Rental Evidence",
                f"### A. Official Gobierno de Canarias *Viviendas Vacacionales* Registry (<=150 m): `{len(vv_matches)}`",
            ])
            if vv_matches:
                md.append("| Code | Name | Plazas | Dist (m) | Address |")
                md.append("| :--- | :--- | ---: | ---: | :--- |")
                for vm in vv_matches:
                    md.append(f"| `{vm['id']}` | {vm['name']} | {vm['plazas']} | {vm['dist_m']} | {vm['address']} |")
            else:
                md.append("- No officially registered *Vivienda Vacacional* within 150 m.")

            md.extend([
                "",
                f"### B. Google Maps Places API (New) `searchNearby` (<=200 m): HTTP `{places_obj['http_status']}` (`{len(places_obj['items'])}` total, `{len(lodging_hits)}` lodging)",
            ])
            if places_obj["items"]:
                md.append("| Place Name | Type | Status | Dist (m) | Address |")
                md.append("| :--- | :--- | :--- | ---: | :--- |")
                for pl in places_obj["items"]:
                    md.append(f"| {pl['name']} | `{pl['primary_type']}` | `{pl['status']}` | {pl['dist_m']} | {pl['address']} |")
            elif places_obj.get("error"):
                md.append(f"- API note: `{places_obj['error']}`")
            else:
                md.append("- No Places returned within 200 m (or Places skipped).")

            doc_path.write_text(_scrub_secret("\n".join(md) + "\n", maps_key), encoding="utf-8")

            records.append(
                {
                    "reference": ref,
                    "codmun": str(row["codmun"]),
                    "municipio": muni,
                    "enp_name": enp_name,
                    "enp_cat": enp_cat,
                    "zone": zone,
                    "inspire_use": s0_use,
                    "ovc_use": str(ovc.get("use") or ""),
                    "construction_year": yr,
                    "era_band": era,
                    "footprint_m2": area_m2,
                    "official_m2": off_area,
                    "ovc_viv_m2": ovc_viv_m2,
                    "ovc_pool_m2": ovc_pool_m2,
                    "ovc_agr_m2": ovc_agr_m2,
                    "hidden_viv_flag": has_hidden_viv,
                    "hsv_pool_m2": max_pool_m2,
                    "vv_count_150m": len(vv_matches),
                    "vv_nearest": vv_matches[0]["name"] if vv_matches else "",
                    "places_total_200m": len(places_obj["items"]),
                    "places_lodging_200m": len(lodging_hits),
                    "places_nearest_lodging": lodging_hits[0]["name"] if lodging_hits else "",
                    "ext_count": len(ext_info),
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "doc_path": str(doc_path),
                    "img_3d_path": str(img_path),
                    "ge3d_url": ge3d_u,
                    "idecan_url": idecan_u,
                    "ok_3d": ok3d,
                    "geometry": geom_4083,
                }
            )
            print(
                f"  [{len(records)}/{len(enp)}] {ref} | {enp_name} | yr={yr_txt} | "
                f"viv={ovc_viv_m2:.0f}m2 | pool={ovc_pool_m2:.0f}/{max_pool_m2:.1f}m2 | "
                f"VV={len(vv_matches)} | lodging={len(lodging_hits)} | 3D={'OK' if ok3d else 'FAIL'}"
            )
    finally:
        vrt_src.close()

    res_gdf = gpd.GeoDataFrame(records, crs="EPSG:4083")
    if args.limit == 0:
        out_gpkg = cdir / "SouthTenerife_Coast_ENP44_Audit.gpkg"
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td) / out_gpkg.name
            res_gdf.to_file(tmp, layer="enp44_audit_enriched", driver="GPKG")
            shutil.copy2(tmp, out_gpkg)

        # Write segregated Master Report
        n_hidden = int(res_gdf["hidden_viv_flag"].sum())
        n_vv = int((res_gdf["vv_count_150m"] > 0).sum())
        n_lodg = int((res_gdf["places_lodging_200m"] > 0).sum())
        n_pool = int((res_gdf["hsv_pool_m2"] > 0).sum())
        n_ext = int((res_gdf["ext_count"] > 0).sum())
        era_cnt = res_gdf["era_band"].value_counts().to_dict()

        master = [
            "# Protected Natural Areas (EENNPP) - Deterministic 44-Building Audit Report",
            "",
            f"Generated: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Scope: **`44`** Catastro buildings inside Tenerife Coastal EENNPP (`100%` deterministic — zero VLM calls).",
            "",
            "## Executive Findings",
            f"- **Construction era (`Catastro beginning`):** `pre_1994`: **`{era_cnt.get('pre_1994', 0)}`** | `1994_2016`: **`{era_cnt.get('1994_2016', 0)}`** | `post_2017`: **`{era_cnt.get('post_2017', 0)}`** | `unknown`: `{era_cnt.get('unknown', 0)}`",
            f"- **Hidden residential discrepancy (INSPIRE `2_agriculture` vs. OVC `VIVIENDA`):** **`{n_hidden}`** of `{int((res_gdf['inspire_use'] == '2_agriculture').sum())}` agricultural ENP buildings",
            f"- **HSV swimming pool detected within `25 m`:** **`{n_pool}`** buildings",
            f"- **Official Canarias *Vivienda Vacacional* match (`<=150 m`):** **`{n_vv}`** buildings",
            f"- **Google Places API (New) `lodging` match (`<=200 m`):** **`{n_lodg}`** buildings",
            f"- **Unmapped Stage 2/3 extension on same RC:** **`{n_ext}`** buildings",
            "",
            "## Data Sources Used (Airbnb / Booking / Vrbo Alternative)",
            "- **Spanish Catastro OVC (`Consulta_DNPRC`):** exact taxed unit breakdown (`VIVIENDA`, `DEPORTIVO`, `AGRARIO`) and construction year.",
            "- **Gobierno de Canarias Open Data (`datos.canarias.es`):** official *Registro General Turistico* CSV of licensed *Viviendas Vacacionales* (replaces restricted Airbnb/Booking/Vrbo APIs for legal registry cross-checks).",
            "- **Google Maps Places API (New) (`MAPS_DEMO_KEY`):** detects indexed `Vrbo Property` / `lodging` / commercial listings within `200 m`.",
            "- **3D Oblique Renders:** `180 m x 180 m` GRAFCAN `0.125 m/px` orthophoto draped on AWS Terrarium `z=14` DEM (`1.0x` true scale) with extruded INSPIRE `BuildingPart` wireframes.",
            "",
            "## Full Index of All 44 ENP Building Dossiers",
            "",
            "| REFCAT | ENP | Mun. | Built | INSPIRE | OVC Viv m2 | OVC/HSV Pool | VV | Places Lodging | 3D |",
            "| :--- | :--- | :--- | ---: | :--- | ---: | ---: | ---: | :--- | :--- |",
        ]
        s_gdf = res_gdf.sort_values(
            ["hidden_viv_flag", "places_lodging_200m", "vv_count_150m", "ovc_viv_m2", "footprint_m2"],
            ascending=[False, False, False, False, False],
        )
        for _, r in s_gdf.iterrows():
            yr_t = str(int(r["construction_year"])) if pd.notna(r["construction_year"]) else "-"
            lodg_t = r["places_nearest_lodging"] if r["places_nearest_lodging"] else "-"
            master.append(
                f"| [`{r['reference']}`](enp_44_dossiers/{r['reference']}.md) | {r['enp_name']} | {r['municipio']} | "
                f"{yr_t} | `{r['inspire_use'] or '-'}` | **{r['ovc_viv_m2']:.0f}** | "
                f"{r['ovc_pool_m2']:.0f} / {r['hsv_pool_m2']:.1f} | {int(r['vv_count_150m'])} | {lodg_t} | "
                f"[3D](enp_44_dossiers/img_3d/{r['reference']}_3d.jpg) |"
            )

        master_path = cdir / "ENP_44_Master_Report.md"
        master_path.write_text(_scrub_secret("\n".join(master) + "\n", maps_key), encoding="utf-8")
        print(f"Saved Master Report: {master_path}")
        print(f"Saved Enriched GPKG: {out_gpkg}")

    print(f"=== DONE in {time.time() - t0:.1f}s | docs={len(records)} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
