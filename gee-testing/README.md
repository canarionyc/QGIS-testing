# Tenerife Rural → Urban Expansion (2017–2025) — GEE 64-D Embeddings Export

Exported from Google Earth Engine project `gee-test-518516` using **Google Satellite Embedding V1 (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`)**, 10 m native resolution, all 64 dimensions (`A00`–`A63`).

## Deliverables in This Folder

| File | Type | CRS | Description |
| :--- | :--- | :--- | :--- |
| `tenerife_urban_expansion_2017_2025_10m.tif` | GeoTIFF (Byte, LZW/Deflate + pyramids) | `EPSG:32628` | Full-island 10 m categorical map (`8250 × 6600` px) |
| `tenerife_urban_expansion_2017_2025_10m.qml` | QGIS Style | — | Auto-loads when opening the GeoTIFF (Sky Blue = 2017 Urban, Hot Magenta = 2017–2025 Expansion, Rural = transparent) |
| `tenerife_rural_to_urban_patches_2017_2025.gpkg` | GeoPackage (Polygons) | `EPSG:32628` | **1,146** rural→urban expansion polygons `≥ 400 m²` sorted by `area_m2` descending (`patch_id`, `area_m2`, `area_ha`, `period`) |
| `tenerife_rural_to_urban_patches_2017_2025.qml` | QGIS Style | — | Auto-loads when opening the GeoPackage (magenta fill + gold border) |
| `tenerife_urban_expansion_2017_2025.png` | PNG Preview | — | Mobile-friendly island overview + 10 m Sentinel-2 before/after zooms |
| `tenerife_urban_expansion_gee.js` | GEE Code Editor Script | — | Paste into https://code.earthengine.google.com/ to explore live |
| `export_tenerife_10m.py` | Python Script | — | Reproducible 92-tile 10 m GEE downloader (`C:\Python312\python.exe`) |
| `stitch_and_vectorize.py` | PyQGIS / GDAL Script | — | Stitches tiles + polygonizes patches (`C:\OSGeo4W\bin\python-qgis-ltr.bat`) |
| `centroids.json` | JSON | — | Tenerife 64-D class centroids derived from ESA WorldCover v200 (2021) |

## Raster Class Values (`tenerife_urban_expansion_2017_2025_10m.tif`)

- `0` = NoData / Ocean
- `1` = Rural / Non-urban land (`174,021.1 ha`)
- `2` = Existing Urban in 2017 (`28,540.3 ha` / `285.40 km²`)
- `3` = **New Rural → Urban Expansion, 2017 → 2025** (`396.7 ha` raw 10 m; **`379.8 ha`** across **1,146 polygons ≥ 400 m²**; largest patch = `11.72 ha`)

## Method Summary

1. **64-D Class Centroids (`centroids.json`)**: Computed unit-normalized mean 64-D embedding vectors on Tenerife's 2021 embeddings for ESA WorldCover v200 classes: `50` (Built-up) vs. `10` (Trees), `20` (Shrubland), `30` (Grassland), `40` (Cropland), and `60` (Bare/Volcanic).
2. **Urban Margin**: For both 2017 and 2025, `margin = cos_sim(pixel, Built-up) - max(cos_sim(pixel, Rural classes))`.
3. **Rural → Urban Rule**: `margin_2017 < -0.02` AND `margin_2025 > 0.02` AND `1 - cos_sim(e2017, e2025) > 0.10`. Requiring both a semantic transition into Built-up and a real 64-D vector shift filters out the 2023 Corona Forestal wildfire and stable greenhouses.

## Quick Open in QGIS
1. Add a basemap (GRAFCAN Ortofoto or Google Satellite).
2. Drag in `tenerife_urban_expansion_2017_2025_10m.tif` and/or `tenerife_rural_to_urban_patches_2017_2025.gpkg` — both auto-style via their matching `.qml` files.
3. Open the Attribute Table of `tenerife_rural_to_urban_patches_2017_2025.gpkg` and click top rows (`patch_id = 1, 2, 3...`) with **Zoom to Feature** to inspect the largest new developments first.
