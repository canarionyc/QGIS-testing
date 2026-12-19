# Cascading Orthophoto Cache and Virtual Raster (VRT) Engine

Reusable local tile-caching and multi-tier fallback architecture for GRAFCAN orthophotos across all QGIS projects and computer vision (CV) pipelines in `C:\dev\QGIS-testing`.

---

## 1. Why Live WMS Lags in QGIS

When panning or zooming a live WMS layer (`OrtoUrb` or `OrtoExpress`), QGIS sends an HTTP `GetMap` request for the exact pixel rectangle of the current viewport. Shifting the canvas by even one pixel misses the HTTP cache and forces GRAFCAN's server to render and stream a fresh image.

Replacing viewport-based requests with a **fixed global metric grid** (`256 m x 256 m` tiles snapped to multiples of `256` in `EPSG:32628`) solves both problems:
- **Repeatability:** Every project overlapping the same ground maps to the exact same tile filenames (`E336128_N3100288.tif`).
- **Idempotency:** Existing valid tiles are skipped automatically (`0.1 s` for 84 cached tiles over El Fraile).
- **CV Readiness:** Each cached GeoTIFF carries an exact metric affine transform ready to feed directly into PyTorch, DINOv3, or SAM 2 without re-sampling.

---

## 2. Multi-Tier Cascading Architecture

Instead of forcing QGIS to manage multiple HTTP cache folders, the fetcher builds a single **GDAL Virtual Raster (`.vrt`)** combining local cache folders in priority order, with live WMS positioned underneath for uncached areas.

| Priority | Layer / Cache Tier | Resolution | Source | Role |
| --- | --- | --- | --- | --- |
| **1 (Highest)** | `grafcan_ou_125mm` | `0.125 m/px` | `ServicioWMS/OrtoUrb` (`OU`) | Urban and peri-urban high-detail cache |
| **2 (Medium)** | `grafcan_oe_250mm` | `0.250 m/px` | `ServicioWMS/OrtoExpress` (`ortoexpress`) | Wider rural/territorial cache |
| **3 (Lowest)** | Live GRAFCAN WMS | Variable | `idecan1.grafcan.es` | On-demand fallback outside cached zones |

During downloads, the fetcher also checks each `OrtoUrb` tile for uniform white/black coverage (`std < 1.5` or `mean > 252`). Blank tiles outside urban coverage automatically fall back to `OrtoExpress` before writing atomically (`.tmp.tif` followed by `os.replace`) into the cache.

---

## 3. How the Auto-Updating VRT Engine Works

The VRT builder inside [fetch_ortho_tiles.py](../QGIS_projects/urban_aerial_police/src/fetch_ortho_tiles.py) scans every folder listed under `vrt.cache_tiers` in [config.yaml](../QGIS_projects/urban_aerial_police/config.yaml) and produces:
- **`grafcan_cascading_cache.vrt`** — Lightweight XML index referencing all cached GeoTIFFs across tiers.
- **`grafcan_cascading_cache.vrt.ovr`** — External pyramid overviews for fast zoomed-out panning.

Key design rules:
- **Painter's Order (last overrides first):** `cache_tiers` is ordered from **lowest priority to highest priority**. Because GDAL renders listed sources sequentially, `grafcan_ou_125mm` is placed last so 12.5 cm tiles always override 25 cm tiles where both exist.
- **Native Peak Resolution (`resolution="highest"`):** The VRT keeps `0.125 m/px` resolution even when coarser tiers are included.
- **Transparent Gaps (`addAlpha=True`):** Uncached rectangles between municipalities expose alpha `0` (transparent) instead of black pixels, so the layer underneath shows cleanly through gaps.
- **RGBA-Safe External Pyramids (`DEFLATE`):** JPEG overview compression does not support a 4th alpha band and breaks transparency. The engine explicitly builds external `.ovr` pyramids with `COMPRESS_OVERVIEW=DEFLATE`, `PREDICTOR_OVERVIEW=2`, `TILED_OVERVIEW=YES`, and `NUM_THREADS=ALL_CPUS` using `AVERAGE` resampling (default levels: `[2, 4, 8, 16, 32]`).
- **Stale Pyramid Cleanup:** Whenever the VRT is rebuilt, any previous `.ovr` file is deleted before generating fresh pyramids so newly downloaded municipalities appear immediately at all zoom levels.

---

## 4. CRS Alignment (`EPSG:32628` Cache vs. `EPSG:4083` Projects)

- GRAFCAN `OrtoUrb` (`OU`) supports **`EPSG:32628`** (WGS 84 / UTM 28N) and does **not** advertise `EPSG:4083` (REGCAN95 / UTM 28N).
- Therefore, raw cache tiles and the cascading VRT are stored natively in **`EPSG:32628`**, while QGIS projects (`Arona.qgs`) and per-AOI Cloud-Optimized GeoTIFFs (`ElFraile_Orto_125mm_4083.cog.tif`) run in **`EPSG:4083`**.
- QGIS reprojects the VRT to `EPSG:4083` on the fly with sub-meter consistency in Tenerife, and the `--out-cog` step warps cleanly to `EPSG:4083` when a standalone single-file raster is needed.

---

## 5. QGIS Setup and Preventing Hidden WMS Requests

1. Add `grafcan_cascading_cache.vrt` via **Add Raster Layer** (`Ctrl+Shift+R`) — never Add Vector Layer (`Ctrl+Shift+V`).
2. Place `grafcan_cascading_cache.vrt` directly **below** vector overlays (`CLA`, Catastro, detections) and **above** the live GRAFCAN WMS layer.
3. **Important QGIS caveat:** If a live WMS layer underneath remains checked, QGIS can still send hidden network requests for covered pixels. Prevent lag using either approach:
   - **Recommended:** Uncheck the live WMS while working inside cached areas, and re-check it only when panning to new uncached territory.
   - **Scale-based fallback:** Open *Layer Properties -> Rendering -> Scale Dependent Visibility* on the live WMS and limit it to zoomed-out scales (for example, `1:15000` to `1:500000`), keeping local 12.5 cm rendering instantaneous at street/parcel scale.

---

## 6. CLI Reference

Always run with the OSGeo4W PyQGIS launcher so `GDAL_DATA` and `PROJ_DATA` are configured automatically:

**Fetch a named AOI, build its COG, and auto-update the cascading VRT:**
```powershell
C:\OSGeo4W\bin\python-qgis-ltr.bat QGIS_projects\urban_aerial_police\src\fetch_ortho_tiles.py --aoi el_fraile --config QGIS_projects\urban_aerial_police\config.yaml
```

**Populate cache and update VRT only (skip per-AOI COG):**
```powershell
C:\OSGeo4W\bin\python-qgis-ltr.bat QGIS_projects\urban_aerial_police\src\fetch_ortho_tiles.py --aoi el_fraile --no-cog --config QGIS_projects\urban_aerial_police\config.yaml
```

**Fetch tiles intersecting specific vector polygons (e.g., Suelo Rustico):**
```powershell
C:\OSGeo4W\bin\python-qgis-ltr.bat QGIS_projects\urban_aerial_police\src\fetch_ortho_tiles.py --vector "path\to\CLA.shp" --where "ETIQUETA LIKE 'SR%'" --buffer 50 --no-cog --config QGIS_projects\urban_aerial_police\config.yaml
```

**Fetch an arbitrary bounding box (e.g., another municipality):**
```powershell
C:\OSGeo4W\bin\python-qgis-ltr.bat QGIS_projects\urban_aerial_police\src\fetch_ortho_tiles.py --bbox 342000 3102000 345000 3105000 --bbox-crs EPSG:4083 --no-cog --config QGIS_projects\urban_aerial_police\config.yaml
```

**Rebuild the cascading VRT and pyramids from existing caches (no network calls):**
```powershell
C:\OSGeo4W\bin\python-qgis-ltr.bat QGIS_projects\urban_aerial_police\src\fetch_ortho_tiles.py --rebuild-vrt-only --config QGIS_projects\urban_aerial_police\config.yaml
```

**Skip VRT update during a quick tile fetch:**
Add `--no-vrt` to any download command.

---

## 7. Adding a New Cache Tier

To add a new imagery source (for example, a 2024-2026 `OrtoExpress` 25 cm cache or a custom drone orthomosaic folder):
1. Place its georeferenced `.tif` tiles in a dedicated folder under `H:\My Drive\Programming & GIS\GIS & Mapping\data\ortho_cache\`.
2. Insert the folder path into `vrt.cache_tiers` in [config.yaml](../QGIS_projects/urban_aerial_police/config.yaml) at the exact priority position (top = lowest priority, bottom = highest priority).
3. Run `--rebuild-vrt-only`. Reloading the layer in QGIS reflects the new tier immediately.

*(Note: Keep all tiers in the same CRS, `EPSG:32628`, for zero-overhead `gdalbuildvrt` assembly.)*
