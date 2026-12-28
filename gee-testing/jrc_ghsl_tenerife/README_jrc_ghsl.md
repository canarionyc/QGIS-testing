# JRC GHSL (P2023A) Urbanization Analysis — Tenerife (Google Earth Engine)

Implemented from `gee-testing/european_urban_expansion_methods.md` using all five European Commission JRC GHSL P2023A layers directly via Google Earth Engine (`project='gee-test-518516'`).

## Layers Exported (QGIS-Ready GeoTIFFs, `EPSG:32628`)
1. **`GHS_BUILT_S`** (`south_tenerife_ghs_built_s_pop_1975_2025_100m.tif`) — 100 m built-up surface (`built_surface`, `built_surface_nres`) separating **Residential** vs **Non-Residential** footprints (1975–2030, 5-year epochs).
2. **`GHS_BUILT_C`** (`south_tenerife_ghs_built_c_2018_10m.tif`) — **10 m** morphological & functional settlement classes (2018): residential vs non-residential by height class (`<=3 m`, `3-6 m`, `6-15 m`, `15-30 m`, `>30 m`).
3. **`GHS_BUILT_H`** (`south_tenerife_ghs_built_h_2018_100m.tif`) — 100 m Average Net Building Height (ANBH, meters, 2018).
4. **`GHS_POP`** (bundled in `south_tenerife_ghs_built_s_pop_1975_2025_100m.tif`) — 100 m population counts (1975–2030).
5. **`GHS_SMOD_V2-0`** (`tenerife_ghs_smod_1975_2025_1km.tif`) — 1 km official Eurostat/JRC **Degree of Urbanisation (DEGURBA)** settlement tiers across all of Tenerife (1975, 2000, 2025).

## Key Quantitative Findings (South Tenerife, 9 Municipalities, 871 km^2)
- **True Building Footprint (vs. Esri LULC):** GHSL measures **24.26 km^2** of actual building roofs in 2025 (**20.42 km^2 Residential** + **3.84 km^2 Non-Residential**), compared to ~129–160 km^2 in Esri's global LULC (which inflates urban area with roads, quarries, bare basalt, and greenhouses).
- **50-Year Growth (1975 -> 2025):**
  - Total built surface grew **+6.87 km^2 (+39.5%)**, from 17.39 km^2 (1975) to 24.26 km^2 (2025).
  - Population grew **+84,755 (+65.1%)**, from 130,240 (1975) to 214,995 (2025).
  - Land uptake per capita **dropped from 145.6 m^2/person (1990 peak) to 109–113 m^2/person (2010–2025)**—showing vertical tourist/urban densification rather than pure low-density sprawl.
- **Top Municipal Gainers (1975 -> 2025):**
  - **Granadilla:** +185.6 ha (+123.5 ha Res, +62.1 ha Non-Res; +15,964 pop)
  - **Arona:** +110.2 ha (+85.8 ha Res, +24.4 ha Non-Res; +29,257 pop)
  - **Adeje:** +96.6 ha (+87.6 ha Res, +9.0 ha Non-Res; +16,625 pop)
  - **Guia de Isora:** +96.4 ha (+77.7 ha Res, +18.7 ha Non-Res; +7,610 pop)
- **Important P2023A Temporal Caveat:** GHSL P2023A observed satellite imagery ends in **2018–2020**; its `2025` and `2030` grids are model extrapolations (explaining why 2020->2025 appears nearly flat at +0.02 km^2). Use **GHSL** for the authoritative 1975–2020 baseline, 10 m morphology/height, and DEGURBA urbanization—and pair with live **2025 Sentinel-2** (`PlanetaryComputer-testing/sentinel2_pgi_greenhouses_vs_concrete`) for post-2020 builds.

## Files
- Script: `run_jrc_ghsl_tenerife.py`
- Figures:
  - `01_ghsl_50yr_trajectory_south_tenerife.png`
  - `02_ghsl_10m_morphology_height_pop.png`
  - `03_ghsl_smod_degurba_tenerife_1975_2025.png`
- CSVs:
  - `ghsl_south_tenerife_1975_2030.csv`
  - `ghsl_south_municipalities_1975_2025.csv`
