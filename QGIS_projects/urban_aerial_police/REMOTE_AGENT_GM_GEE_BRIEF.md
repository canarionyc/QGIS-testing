# Remote Agent Brief: Adding Google Earth Engine (GEE) & Google Maps Platform (GMP)

Handoff specification for adding temporal satellite intelligence (GEE) and place/3D/Street View verification (GMP) to the **Urban Aerial Police** project (`South & West Tenerife Coastal Corridor`).

---

## 1. Project Context & Existing Assets

- **Project root:** `C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\`
- **Primary CRS:** `EPSG:4083` (REGCAN95 / UTM Zone 28N) — always transform to **`EPSG:4326`** (`lat`, `lon`) when calling GEE or GMP APIs.
- **Key GeoPackages (`coastal_corridor/`):**
  - `SouthTenerife_Coast_Stage0_Audit.gpkg` (`coastal_zones_2500m`: 12, `cla_coastal_sr`: 1,089, `sr_buildings_flagged`: 4,678)
  - `SouthTenerife_Coast_Stage2_Candidates.gpkg` (`sam2_candidates_p90`: 2,535, `pending_vlm_queue`: 2,417)
  - `SouthTenerife_Coast_Stage3_VLM.gpkg` (`vlm_gemini_enp_p90`: 44, already enriched with `lat`, `lon`, `osm_name`, `place_context`, `gmaps_url`, `ge3d_url`, `idecan_url`, `catastro_url`)
  - `SouthTenerife_Coast_AgriPool_Audit.gpkg` (`agri_with_pool_25m`: 420, `agri_nearby_pools`: 741 — includes `174` `swimming_pool` hits and `5` ENP hits)
- **PostgreSQL / PostGIS workbench DB:** `localhost:5432`, database `urban_aerial_police`, schema `tenerife_coast` (`9` tables + `3` views: `v_fraud_agri_with_pool`, `v_enp_confirmed_viviendas`, `v_municipality_scoreboard`).
- **Regional QGIS project:** `coastal_corridor/SouthTenerife_Coast.qgs`
- **Published GitHub Pages map:** `C:\dev\Canary-Islands-Land-Classification\Tareas\Trabajo_Fin_Asignatura\` (`map.html`).
- **Featured case study:** `38001A00400128` (*Barranco del Infierno*, Adeje, `SRPN`, declared `2_agriculture` `492.2 m2` with `126.0 m2` swimming pool).

---

## 2. Billing & Credential Guardrails

- **Google One AI Credits (`SOP.3395-3797-7211-71458`, `$24.99`):** Consumer-only Google Play credits. They **cannot** be redeemed in GCP, Google Earth Engine, Google Maps Platform, or Google AI Studio.
- **Google Earth Engine (GEE):** Free for **academic / non-commercial** projects. Register a non-commercial Earth Engine Cloud project (`https://earthengine.google.com/noncommercial/`) and authenticate via `earthengine authenticate`.
- **Google Maps Platform (GMP):** Use the free monthly tier or the public **Maps Demo Key** for prototyping; restrict production keys by HTTP referrer / API scope.
- **Secrets rule:** Never print, echo, log, or commit any API key, service account JSON, or token. Load credentials from environment variables or User Registry only.

---

## 3. Track A — Google Earth Engine (GEE) Roadmap

Install Python client: `pip install earthengine-api geemap` (separate from PyTorch stack).

### A1. Temporal Construction-Year Estimation (*Prescripción Urbanística*)
- **Why:** Under Canary Islands *Ley 4/2017*, serious infractions on protected rural land (`SRPN`/ENP) do not prescribe, while older buildings on ordinary rural land may qualify as *fuera de ordenación* if pre-plan or prescribed.
- **Datasets:**
  - `COPERNICUS/S2_SR_HARMONIZED` (2017–2026): annual cloud-masked median `NDBI`, `NDVI`, and `BSI` deltas per polygon.
  - `GOOGLE/DYNAMICWORLD/V1` (2015–present): annual `built` probability series per polygon.
- **Targets:** `stage3_enp_vlm` (44), `agri_pool_suspects` (`174` `swimming_pool` rows first), and top hotspots in `stage2_pending_vlm` (e.g., `38006A00400280`, `001100100CS40D`).
- **Output columns:** `gee_first_built_year`, `dw_built_2017`, `dw_built_2025`, `dw_built_delta`, `ndbi_delta`.

### A2. AlphaEarth Foundations 64-Dim Annual Satellite Embeddings
- **Dataset:** `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` (`10 m` resolution, 64-dim unit vectors, `A00..A63`).
- **Two high-value experiments:**
  1. **Change screening (`2017/2018 -> 2025`):** Compute `1 - dot(emb_2018, emb_2025)` cosine distance across all `208.3 km2` of coastal `SR*` to catch newly cleared plots or constructions across the entire corridor (and compare against Stage 2 DINOv2 detections).
  2. **Land-use separability check:** Test whether a simple linear/logistic probe on the 64-dim embeddings separates confirmed informal dwellings (`38006A00400280`, Barranco de Erques) from legal banana agriculture (`SRPA`) and volcanic scrub (`Malpaís`).

### A3. Open Buildings Temporal 2.5D Coverage Check
- **Dataset:** `GOOGLE/Research/open-buildings-temporal/v1`.
- **First step:** Run a 5-second coverage check over Tenerife (`28.0°N to 28.4°N`, `-16.9°W to -16.3°W`). If covered, extract `building_height` and multi-year `building_presence`; if uncovered (Canary Islands are sometimes outside continental Africa/Asia tiles), log clearly and skip.

---

## 4. Track B — Google Maps Platform (GMP) Roadmap

> **Mandatory rule for the remote agent:** Before writing, editing, or reviewing ANY Google Maps Platform code, load the **`google-maps-platform`** skill and follow its mandatory Section 1 grounding workflow (fetch `https://www.gstatic.com/googlemapsplatform-agent-skills/index.json?client=<agent-id>` and matched sub-skills first).

### B1. Places API (New) Nearby Search — Tourist / Commercial Use Detection
- **Endpoint:** Places API (New) `searchNearby` (do not use legacy Places endpoints).
- **Minimal FieldMask (cost discipline):** `places.displayName,places.primaryType,places.types,places.googleMapsUri`
- **Targets:** `agri_pool_suspects` (`174` `swimming_pool` buildings — especially the `5` ENP hits) and `stage3_enp_vlm` (`44` rows).
- **Goal:** Detect *viviendas vacacionales*, boutique hotels, restaurants, sports centers, or shops operating inside `SR*`/ENP or inside buildings declared as `2_agriculture` (extending the OSM hit on `GID 1430` *Surfcenter Playa Sur*).

### B2. Street View Static API Metadata Check (`$0` / Free)
- **Endpoint:** `https://maps.googleapis.com/maps/api/streetview/metadata?location={lat},{lon}&key=...`
- **Cost:** Metadata requests are free (`$0`). Run this first across all `44` `stage3_enp_vlm` rows + `5` ENP `agri_pool_suspects` + top `20` `agri_pool_suspects` to record `sv_status`, `sv_date`, and `sv_pano_id`. Only fetch actual imagery for confirmed `sv_status == "OK"` roadside infractions.

### B3. Solar API (`buildingInsights:findClosest`) Coverage Check
- Check South Tenerife coverage on 3 sample points (El Fraile, Granadilla Airport buffer, Adeje Barranco del Infierno). If covered, test pulling DSM height and roof segment pitch for **Granadilla Tenerife South Airport *servidumbres aeronáuticas*** feasibility.

### B4. Optional 3D Web Showcase
- Upgrade `C:\dev\Canary-Islands-Land-Classification\Tareas\Trabajo_Fin_Asignatura\` with a standalone 3D viewer page using **`<gmp-map-3d>`** / Photorealistic 3D Tiles showcasing the top ENP infractions (prototype with Maps Demo Key or HTTP-referrer restricted key).

---

## 5. Recommended Execution Order (Low-Cost First)

1. Run **zero-cost checks first**:
   - GEE academic auth + Open Buildings Temporal coverage check (A3)
   - Street View Metadata check (B2, `$0`)
   - Solar API 3-point coverage check (B3)
2. Run **GEE Dynamic World + Sentinel-2** time series (A1) on the `44` ENP detections + `5` ENP `agri_pool_suspects` (plus `38001A00400128` verification).
3. Run **AlphaEarth 64-dim cosine change map** (A2) for coastal `SR*` and compare against Stage 2 `sam2_candidates_p90`.
4. Run **Places API (New)** nearby search (B1) with minimal FieldMask on the `174` `2_agriculture + swimming_pool` suspects + `44` ENP detections.
5. Persist enriched columns into new GeoPackage layer(s) and reload into PostGIS `urban_aerial_police.tenerife_coast` via `load_coastal_to_postgis.ps1` (do not overwrite raw Stage 0/2/3 outputs destructively).

---

## 6. Workspace & Output Conventions

- Avoid emojis/glyphs in code, markdown, and terminal outputs.
- Keep user-facing chat summaries concise and mobile-friendly (Samsung Galaxy S22); save long tables and detailed findings in Markdown files inside `coastal_corridor/`.
- Use `C:\Python312\python.exe` for GEE/GMP/geopandas scripts and `C:\OSGeo4W\bin\python-qgis-ltr.bat` for standalone PyQGIS updates to `SouthTenerife_Coast.qgs`.
- Update `PRESENTATION_NOTES.md` with verified findings and exact coordinates/REFCATs as each track completes.
