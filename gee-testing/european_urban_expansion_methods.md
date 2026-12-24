# European Standards for Urban Expansion & the Urban–Rural Interface (URI)

Reference notes for refining the Tenerife 64-D embedding workflow (`C:\dev\QGIS-testing\gee-testing`) so it isolates **true urban/population expansion** and excludes plastic greenhouses (*invernaderos*), solar parks, and new green parks/orchards.

---

## 1. Why the v1 Model Flagged Greenhouses, Solar Parks & Orchards

Our v1 prototype trained 64-D centroids from **ESA WorldCover v200 (`Map == 50`, Built-up)**. Both ESA WorldCover and **Copernicus HRL Imperviousness** define *built-up/sealed* purely biophysically (soil covered by artificial material), so permanent greenhouses and ground-mounted solar arrays are grouped with concrete/roofs. Meanwhile, irrigated parks/orchards near Arona moved away from arid volcanic scrub toward the urban centroid (which includes urban tree cover/gardens).

---

## 2. How Major European Cities & EU Agencies Measure True Urban Expansion

| Framework / Dataset | Owner | How It Avoids Greenhouses, Solar & Parks | GEE / Open Access |
| :--- | :--- | :--- | :--- |
| **Copernicus Urban Atlas (2012, 2018, 2021)** | EEA / Copernicus CLMS | Separates **Land Use** from sealing: *Urban Fabric* (continuous/discontinuous residential, industrial) is distinct from *Green Urban Areas*, *Arable/Permanent Crops*, and *Greenhouses*, cross-checked with national cadastres | Downloadable vector (covers Santa Cruz–La Laguna FUA) |
| **JRC GHSL (`GHS_BUILT_S`, `GHS_BUILT_C`, `GHS_BUILT_H`, `GHS_SMOD`, `GHS_POP`)** | European Commission JRC | Separates **Residential vs. Non-Residential** (`GHS_BUILT_C`), adds **Building Height** (`GHS_BUILT_H`), and pairs built-up grids with **Population (`GHS_POP`)** so unpopulated solar farms/greenhouses do not register as population expansion | Directly in GEE (`JRC/GHSL/P2023A/...`) |
| **SIOSE Alta Resolución (SIOSE AR) + Catastro** | IGN / Dirección General del Catastro (Spain) | Explicitly codes *invernaderos* (greenhouses), *parques solares*, *zonas verdes*, and *edificación residencial/industrial* as separate polygons | Official Spanish INSPIRE / WFS / ATOM |
| **HRL Imperviousness + Change (10 m)** | Copernicus CLMS | Measures physical soil sealing (note: still counts permanent greenhouses & solar parks as sealed — must be paired with Land Use or SAR/height filters) | Copernicus CLMS |

---

## 3. Remote Sensing Filters Used in Southern Europe (Spain / Almería / Canary Islands)

To strip out non-urban human changes directly in Google Earth Engine:

1. **Eliminate new parks, gardens, and orchards (NDVI rule):**
   - Require `NDVI_2025 < 0.25` **and** `ΔNDVI (2025 - 2017) <= 0.05`. Any pixel getting greener is immediately rejected.
2. **Separate rigid buildings from plastic greenhouses (`invernaderos`):**
   - **Sentinel-1 SAR double-bounce (`VV` / `VH`):** Concrete/masonry vertical walls create strong, temporally stable double-bounce radar backscatter (`VV` high & low temporal variance). Low 2–3 m polyethylene greenhouses scatter weakly and fluctuate with crop/irrigation cycles.
   - **Optical plastic indices (`PGHI` / `NDPI` / SWIR):** Polyethylene film has high Blue/Green reflectance and distinct SWIR absorption, plus seasonal lime whitewashing (*cal*) variance.
   - **3D Height (`nDSM = DSM - DTM`):** LiDAR (Spain PNOA-LiDAR / GRAFCAN) immediately separates multi-story buildings (`> 5 m`) from flat 2–3 m greenhouses and ground-mounted solar panels.
3. **Separate populated urban expansion from unmanned solar parks & rural warehouses:**
   - **VIIRS Nighttime Lights (`NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`):** True residential/commercial expansion emits night light; solar farms and agricultural greenhouses remain dark at night.
   - **Vector cross-check:** OpenStreetMap / Spanish Catastro building footprints (`BU` INSPIRE layer) + road network proximity.

---

## 4. Mapping the Urban–Rural Interface (URI) Line in Europe

Four established European approaches replace arbitrary municipal boundaries with an objective urban–rural boundary line:

1. **DEGURBA & City Clustering Algorithm (Eurostat / JRC / UN):**
   - Clusters contiguous `1 km²` (or `100 m` refined) grid cells by **built-up share + population density** into *Urban Centres*, *Urban Clusters / Semi-dense peri-urban*, and *Rural*. Tracking the outer contour of Urban Clusters from 2017 → 2025 gives the shifting **peri-urban front**.
2. **Percolation Theory on Street Networks & Buildings (Batty, Arcaute et al.):**
   - Connects building footprints or street intersections within a growing radius $d$. At the critical **percolation threshold** (maximum cluster entropy / fractal break), compact urban fabric snaps apart from scattered rural hamlets and highways—yielding a mathematically non-arbitrary **Urban–Rural Interface line**.
3. **Morphological Urban Areas (MUAs) & Weighted Urban Proliferation (WUP — EEA / WSL Switzerland):**
   - Combines **built-up area**, **spatial dispersion**, and **land uptake per person** to separate compact urban infill from fragmented peri-urban sprawl.
4. **Wildland– / Rural–Urban Interface (WUI / URI — JRC Europe):**
   - Maps the interface as a **transition belt** (typically 50–500 m) where residential structures meet rural/vegetated land—widely used in Mediterranean Europe and the Canary Islands for wildfire exposure and *suelo rústico* encroachment monitoring.

---

## 5. Recommended "True Urban Expansion v2" Pipeline for Tenerife (in GEE)

Combine:
1. **64-D Satellite Embeddings (`2017` vs `2025`)** trained on **pure urban residential/commercial samples** (explicitly adding **Greenhouses**, **Solar Parks**, and **Urban Parks/Orchards** as separate *non-urban* classes in the centroid/classifier!).
2. **Sentinel-1 SAR `VV` backscatter increase (`ΔVV > +1.5 dB`)** to confirm new vertical/rigid masonry structures.
3. **Sentinel-2 NDVI cap (`NDVI_2025 < 0.25`, `ΔNDVI <= 0`)** to block new parks/orchards.
4. **Morphological / Percolation Urban–Rural Interface Contour (2017 vs 2025):** Dilate-and-erode (morphological closing at 150–200 m) of true urban footprint to draw a clean **2017 interface line** vs **2025 interface line**, highlighting where the frontier actually advanced into rural Tenerife.
