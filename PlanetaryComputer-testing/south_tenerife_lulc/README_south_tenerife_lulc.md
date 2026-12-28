# South of Tenerife: Decennial Land Use Change (2015-2025)

Generated from Microsoft Planetary Computer STAC APIs using adapted notebooks based on:
- `PlanetaryComputerExamples-main/datasets/io-lulc/io-lulc-annual-v02-example.ipynb`
- `PlanetaryComputerExamples-main/datasets/sentinel-2-l2a/sentinel-2-l2a-example.ipynb`

## Output Files
- **Executed Notebook (inspect/re-run tomorrow):** `south_tenerife_lulc_change.ipynb`
- **Generator/Runner Script:** `build_and_run_notebook.py`
- **Plots (mobile portrait layout):**
  - `01_south_tenerife_lulc_2017_2023.png` — Esri 10 m LULC (2017, 2023, and key transitions)
  - `02_south_tenerife_lulc_stats.png` — Annual curves, municipal net built change, and sources of gross new built
  - `03_south_tenerife_decennial_s2_2015_2025.png` — Exact 10-year cloud-free Sentinel-2 L2A pair (18 Dec 2015 vs 07 Dec 2025) + spectral change hotspots
- **CSV Tables:**
  - `south_tenerife_lulc_yearly_km2.csv`
  - `south_tenerife_municipality_change_ha.csv`
  - `south_tenerife_new_built_sources.csv`

## Study Area
9 municipalities from `data/gobcan_unidades-administrativas_municipios/municipios.shp` (`EPSG:32628`):
Adeje, Arona, San Miguel de Abona, Granadilla de Abona, Vilaflor, Guia de Isora, Santiago del Teide, Arico, Fasnia (**871.24 km^2** total land area).

## Key Quantitative Findings

### 1. Esri 10 m Annual LULC (`io-lulc-annual-v02`, 2017-2023)
- **Longest classified 10 m LULC span on Planetary Computer:** 2017 to 2023 (7 annual maps).
- **Urban expansion leaders (net Built Area):**
  - **Granadilla de Abona:** +115.4 ha net (+547.2 ha gross gain)
  - **San Miguel de Abona:** +102.8 ha net (+188.2 ha gross gain)
  - **Santiago del Teide:** +10.1 ha net
  - **Vilaflor:** +8.7 ha net
- **Gross New Built Area (1,525.7 ha across all 9 municipalities):**
  - 47.7% (728.5 ha) converted from Rangeland
  - 27.2% (414.8 ha) converted from Crops
  - 24.0% (365.8 ha) converted from Bare ground
  - 1.0% (15.9 ha) from Water (coastal reclamation, notably Port of Granadilla)
- **Forest / Tree Loss:** -1,385 ha net (-29.0%), concentrated heavily in **Arico** (-989.7 ha) and **Granadilla** (-309.0 ha), matching the pine *corona forestal* wildfire/drought loss by 2023.
- **Methodological caveat (important for volcanic Canary Islands):** Global Sentinel-2 neural classifiers oscillate on arid basaltic slopes and white plastic greenhouses (*invernaderos*), causing apparent negative net built-area values in Guia de Isora (-294 ha), Arico (-280 ha), and Adeje (-198 ha) where 2017 scattered rural tracks/greenhouses/rock were reclassified to Rangeland in 2023.

### 2. Exact 10-Year Sentinel-2 L2A Verification (`2015-12-18` vs `2025-12-07`)
- Matched December anniversary pair (0.0-0.4% cloud across tiles `28RCS` and `28RCR`), radiometrically corrected for the post-2022 Sentinel-2 Processing Baseline >= 04.00 `+1000 DN` BOA offset.
- **Coastal urban corridor footprint (`[-16.77, 27.998, -16.47, 28.135]`):**
  - **451.7 ha** of major new bright impervious / construction / port / greenhouse footprint (clearly visible at **Port of Granadilla**, **San Isidro / Charco del Pino**, **TFS Airport apron**, **Las Chafiras**, **El Medano**, and **Costa Adeje**).
  - **1,034.1 ha** of vegetation/greening gain (largely inter-annual rainfall/agricultural greenness differences).

## Notes for Re-Running Tomorrow
- Open `south_tenerife_lulc_change.ipynb` in VS Code or Jupyter (`C:\Python312\python.exe`).
- Modern `stackstac` requires explicit `epsg=32628`, `resolution=10`, `rescale=False` for `io-lulc-annual-v02` (because item `28R-2023` omits `proj:epsg` in STAC metadata) and `dtype="float64"` when using `fill_value=np.nan`.
