# South of Tenerife: Sentinel-1 C-Band SAR (RTC) Experiments

Isolated experiment under `PlanetaryComputer-testing\sentinel1_sar_tenerife` (leaving `PlanetaryComputerExamples-main` strictly read-only).

## Available Data Range on Microsoft Planetary Computer (South Tenerife)
- **`sentinel-1-rtc`** *(Radiometrically Terrain Corrected, dual-pol VV+VH, recommended for steep volcanic terrain)*:
  - **2014-10-04 -> 2026-12-21** (~12.2 years; active via Sentinel-1A/1B/1C/1D)
  - Consistent decennial orbits (2015 -> 2026): **Descending Orbit 96** and **Ascending Orbit 162** (both dual-pol `VV + VH`).
- **`sentinel-1-grd`** *(raw ground-range detected, not terrain-corrected)*:
  - **2014-10-12 -> 2026-12-24**

## Files in This Folder
- Executed Notebook: `south_tenerife_sentinel1_rtc.ipynb`
- Builder/Runner Script: `build_and_run_s1.py`
- Plots:
  - `01_south_tenerife_s1_rtc_2015_2025.png` — Dual-orbit (Desc 96 + Asc 162) 2015 vs 2025 SAR RGB composites and 10-year dB change map
  - `02_s1_concrete_vs_greenhouses_diagnostic.png` — Empirical C-band backscatter comparison between urban concrete, industrial sheds, Canarian *invernaderos*, volcanic rock, and flat asphalt
- Table: `sar_zone_signatures_2015_2025.csv`

## Key Finding: Concrete vs. Canarian Greenhouses (*Invernaderos*)
Testing real South Tenerife zones proved an important physical caveat:
- **Guargacho greenhouses (`VV = -4.07 dB`, `VH = -10.90 dB`)** and **Buzanada greenhouses (`VV = -7.05 dB`, `VH = -14.41 dB`)** overlap directly with **Los Cristianos urban (`VV = -6.03 dB`)**, **Costa Adeje (`-6.57 dB`)**, and **Las Chafiras industrial (`-6.66 dB`)**.
- **Why:** Canary Islands banana/tomato *invernaderos* are built on galvanized steel pipe frames + wire mesh grids (*malla*) enclosing wet banana foliage—creating strong C-band metallic/volume backscatter comparable to concrete walls.
- **Calibration drift:** A systematic `~1.05 to 1.16 dB` VV drift between 2015 (Sentinel-1A) and 2025 (Sentinel-1A/1C) was measured and removed via land-median normalization before computing `2015 -> 2025` change (`611 ha` strong structural gain >= +3 dB; `366 ha` flattening/grading <= -3 dB).
- **Recommended next step to cleanly exclude greenhouses:** Mask Sentinel-1/Sentinel-2 change with authoritative local GIS layers already in `c:\dev\QGIS-testing\data` (**Catastro `constru` / `SIOSE` / `suelo`**) or fuse **Sentinel-2 SWIR Plastic Greenhouse Index** with SAR.
