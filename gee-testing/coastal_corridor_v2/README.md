# South & West Tenerife Coastal Corridor — True Urban Expansion v2 (2017–2025)

Multi-sensor Google Earth Engine (`gee-test-518516`) analysis strictly clipped to the **12 coastal corridor municipalities (`coastal_zones_2500m`, 2.5 km inland band, 263.4 km²)** from El Rosario (Radazul) to Santiago del Teide (Los Gigantes).

## Method Improvements Over v1 (European Multi-Sensor Filtering)

To exclude non-urban human land-use changes (plastic greenhouses, solar parks, new green parks/orchards):
1. **64-D Satellite Embeddings (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`, 2017 vs. 2025):** Added explicit Tenerife **Greenhouse** and **Solar Park** negative centroids alongside all 5 natural/crop classes, replacing WorldCover's coarse built-up label with pure dense urban residential/commercial cores (`urban_pure`).
2. **Sentinel-2 10 m NDVI Blocker:** Required `NDVI_2025 < 0.22` and `ΔNDVI (2025 − 2017) < 0.05` (eliminates new parks, lawns, golf courses, and irrigated orchards).
3. **Sentinel-1 10 m SAR Double-Bounce (`VV_2025 > -10.5 dB`):** Rejects weak-scattering solar arrays (`-11.1 dB`) and flat soil grading.

## 12-Municipality Scoreboard (2017 → 2025, patches ≥ 400 m²)

| Rank | Municipality | Urban 2017 (ha) | New Urban v2 (ha) | Patches | Max Patch (ha) | Growth |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: |
| 1 | **Adeje** | 688.9 | **22.48** | 44 | 12.27 | +3.26% |
| 2 | **Granadilla de Abona** | 412.6 | **9.54** | 23 | 2.15 | +2.31% |
| 3 | Arona | 699.4 | 4.33 | 21 | 0.89 | +0.62% |
| 4 | Candelaria | 565.6 | 3.82 | 31 | 1.24 | +0.68% |
| 5 | Guía de Isora | 109.8 | 3.54 | 11 | 1.70 | +3.22% |
| 6 | Güímar | 324.6 | 2.40 | 7 | 1.43 | +0.74% |
| 7 | El Rosario | 223.8 | 1.82 | 7 | 0.94 | +0.81% |
| 8 | Arafo | 207.4 | 1.68 | 2 | 1.57 | +0.81% |
| 9 | Arico | 184.4 | 1.22 | 7 | 0.43 | +0.66% |
| 10 | Fasnia | 22.2 | 0.16 | 2 | 0.11 | +0.72% |
| 11 | San Miguel de Abona | 249.8 | 0.13 | 2 | 0.09 | +0.05% |
| 12 | Santiago del Teide | 131.6 | 0.05 | 1 | 0.05 | +0.04% |
| — | **TOTAL CORRIDOR** | **3,820.1** | **51.17** | **158** | **12.27** | **+1.34%** |

## Deliverables (`C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2\`)

- `coastal_urban_expansion_v2_2017_2025_10m.tif` (+ `.qml`) — 10 m GeoTIFF clipped to the 12 coastal zones (`EPSG:32628`)
- `coastal_urban_expansion_v2_patches.gpkg` (+ outline-only `.qml`) — 158 polygons (`≥ 400 m²`) with `patch_id`, `municipio`, `area_m2`, `area_ha`, `lon`, `lat`
- `coastal_urban_rural_interface_2017_2025.gpkg` — Morphological Urban–Rural Interface (URI) boundary lines (`uri_2017` and `uri_2025`, 80 m closing, clusters ≥ 2 ha)
- `coastal_corridor_v2_overview.png` — 12-municipality corridor map + ranking bar chart
- `top1_adeje_hires_verification.png` — 2017 Sentinel-2 vs. 12.5 cm GRAFCAN orthophoto + outline-only overlay (top 3 Adeje sites)
- `top2_granadilla_hires_verification.png` — 2017 Sentinel-2 vs. 12.5 cm GRAFCAN orthophoto + outline-only overlay (top 3 Granadilla sites)
