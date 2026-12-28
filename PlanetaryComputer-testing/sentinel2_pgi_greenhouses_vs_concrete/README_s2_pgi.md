# South of Tenerife: Sentinel-2 Native 10 m PGI + SWIR (Greenhouses vs. Cemented Construction, 2015-2025)

Isolated experiment under `PlanetaryComputer-testing\sentinel2_pgi_greenhouses_vs_concrete` (leaving `PlanetaryComputerExamples-main` strictly read-only).

## Data & Method
- **Collection:** Microsoft Planetary Computer `sentinel-2-l2a` (native **10 m** grid; SWIR `B11`/`B12` bilinearly aligned to 10 m).
- **Exact 10-Year Cloud-Free Pair:** `2015-12-18` (0.0-0.4% cloud) vs `2025-12-07` (0.0% cloud), radiometrically normalized for Sentinel-2 Processing Baseline >= 04.00 (`+1000 DN` post-2022 offset).
- **Why SWIR + PGI Works Where RGB & SAR Failed:**
  - Canarian polyethylene/mesh greenhouses (*invernaderos*) transmit crop NIR (`B08`) while absorbing SWIR-2 (`B12`), giving **negative `NDBI` (-0.28 to -0.15)**, **high `B11/B12` (1.53-1.58)**, and **high `PGI` (1.7-3.1)**.
  - Cemented concrete, asphalt, industrial roofs, and volcanic rock sit on the opposite side of feature space: **`NDBI` (-0.02 to +0.24)**, **`B11/B12` (1.00-1.20)**, and **low `PGI` (0.17-0.94)**.

## Key 10-Year Corridor Results (2015 -> 2025)
- **New Cemented / Concrete / Port / Grading (excluding greenhouses):** **415.5 ha**
  - Arona: 185.7 ha | Granadilla: 123.1 ha | Adeje: 35.1 ha | San Miguel: 34.4 ha | Arico: 22.2 ha
- **New Plastic Greenhouses (*invernaderos*):** **232.7 ha**
  - Granadilla: 90.1 ha | Arona: 55.7 ha | Adeje: 31.0 ha | San Miguel: 27.2 ha | Arico: 27.0 ha
- **Persistent Greenhouses (2015 & 2025):** **944.3 ha** (554.5 ha in Arona, 212.3 ha in Granadilla)

## Files in This Folder
- Executed Notebook: `south_tenerife_s2_pgi_decennial.ipynb`
- Builder/Runner Script: `build_and_run_s2_pgi.py`
- Plots:
  - `01_s2_10m_concrete_vs_greenhouses_corridor.png`
  - `02_s2_10m_zoom_verification.png`
- CSV Tables:
  - `corridor_cemented_vs_greenhouses_ha.csv`
  - `s2_pgi_zone_signatures_2025.csv`
