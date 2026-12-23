# Urban Aerial Police — Presentation Notes & Running Observations

Running log of verified findings, edge cases, legal traps, and talking points discovered during the Arona / El Fraile case study. Append new observations chronologically as the project evolves toward the final presentation.

---

## 1. Illegal Informal Parcelations Inside Undivided Rustic *Fincas* (2026-12-19)

**Location:** Estrella del Sur / southwest El Fraile (`SRPA-1`, Oval C).

**Key Catastro references:**
- `38006A00400359` — `8,830 m²`
- `38006A00400384` — `4,846 m²`
- `38006A00400356` — `12,625 m²`
- `38006A00400358` — `16,146 m²`

**Observation:**
What initially looked like "missing yellow Catastro parcels" west of `x = 336200` turned out to be the exact opposite: owners informally carved out paved internal streets, detached villas, and swimming pools across a handful of **huge, unsubdivided rustic *fincas*** without legal parcel subdivision.

**Presentation talking point:**
- This exposes a **parcel-to-building cardinality anomaly** — multiple `1_residential` footprints sharing one oversized rural parcel (`AREA > 3,000 m²`, `N_buildings >= 2`). It is a pure deterministic geometric signal we can score alongside ML detections.

---

## 2. The Catastro vs. *Registro de la Propiedad* Paradox (2026-12-16)

- Unpermitted dwellings in *Suelo Rústico* cannot be legally registered in the **Registro de la Propiedad**, yet **Catastro** (fiscal registry) actively maps and taxes them — often declaring their real residential use explicitly.
- **Verified Arona Stage 0 counts (`CLA.shp` x Catastro INSPIRE `38006`):**
  - Total Arona *Suelo Rústico* (`SR*`): **3,065** buildings (**2,452 = 80.0 %** `1_residential`, `295` `3_industrial`, `219` `2_agriculture`, `99` other/NULL).
  - `SRPA-1` around El Fraile AOI: **296** buildings (**247** `1_residential` vs. `34` `2_agriculture`).
  - Category breakdown (centroid inside zone): `SRPA` `2,684` (`2,167` res), `SRPT` `189` (`141` res), `SRPP` `114` (`92` res), `SRPI` `45` (`27` res; `187` including border overlaps), `SRPN` `31` (`24` res), `SRPL` `2` (`1` res).
- **Digitization shift:** Catastro footprints (`beginLifespanVersion: 2010`) carry a classic **~1–2 m horizontal offset** relative to GRAFCAN's `12.5 cm/px` orthophoto.

---

## 3. Swimming Pools ("Albercas") Coded as Buildings (2026-12-19)

**Case example:** `002200800CS30B` (*CL Trujillo (Estrella Sur) 2*, built `1997`, `1,082 m²` plot).

**Observation:**
A `20.3 m²` kidney-shaped swimming pool was highlighted in red as part of a residential building. Querying live Catastro OVC (`Consulta_DNPRC`) revealed 3 taxable units under that single *diseminado* reference:
1. `VIVIENDA UNIFAMILIAR` — `184 m²` (main house)
2. `APARCAMIENTO / ANEJOS` — `63 m²` (north annex)
3. `DEPORTIVO / DEPORTES AIRE LIBRE` — `19 m²` (kidney-shaped pool)

**Technical detail:**
- `A.ES.SDGC.BU.38006.building.gml` merges all 3 parts into one `MULTIPOLYGON` tagged with the dominant use (`1_residential`).
- `buildingpart.gml` separates them and marks the pool (`002200800CS30B_part1`) with **`numberOfFloorsAboveGround = 0`** (while roofed structures have `>= 1`). Filtering by `floors >= 1` removes pools if desired later.

**Presentation anecdote / policy decision:**
- In the Canary Islands, rural pools are inconsistently reported (some filed as agricultural *albercas*; professor's joke: diving springboards filed as "observation towers to determine water quality"). Leaving pools unexcluded for now avoids masking real fiscal/taxation inconsistencies.

---

## 4. Arona Legal Planning Trap: 1994 PGO Revival & SIPU 2.1 Codes (2026-12-15 / 12-16)

- Arona's newer **2011 PGO** (*Adaptación al D.L. 1/2000 y Ley 19/2003*) was **totally annulled** by the TSJC ruling of **25 April 2014** (`140425_stsjc_anulpgo-sipu.zip`).
- Consequently, the comprehensive municipal plan in force is the **1994 PGO** (`BOC 095/94`, `940609_pgo_ad_itpu-160906-221104-sipu_v02.zip`), complemented locally by *PP El Fraile* (2000) and *MP El Fraile* (2001).
- **Naming trap:** `SRPA-1` is GRAFCAN's standardized **SIPU 2.1** label translating the 1994 PGO's `SNU 16a` (*Suelos No Urbanizable de Interés Agrícola 16a*). Because the PGO is pre-2000, **PIOT** rural protection layers (`CLASIF` in IDECAN WMS) must also be cross-checked for full legal rigor.

---

## 5. Infrastructure Encroachments (`SRPI`) — Reality vs. 1994 CAD (2026-12-16)

- **Best presentation example (Oval B):** The straight north-south `SRPI` corridor (`SNU 19`) southeast of El Fraile shows indisputable buildings sitting directly on or straddling the road reserve.
- **Bad example to avoid:** Further north, the 1994 PGO draws a hard schematic 90-degree corner while the actual asphalt curves smoothly. In real-world planning disputes, reality wins over schematic 1994 CAD geometry.
- **Filtering rule:** Combine overlap area/ratio with Catastro `beginning > 1994` to separate pre-existing *fuera de ordenación* structures from post-1994 encroachments.
- Across Arona, **187** Catastro buildings intersect `SRPI` (**45** with interior centroids).

---

## 6. Why Computer Vision Is Required (Unmapped Settlements & Hard Negatives) (2026-12-16)

- **False negatives of Stage 0 (Catastro-only):**
  - The dense informal cluster immediately east of the blue `SRPT` polygon (NW of El Fraile) has **zero** Catastro building footprints.
  - Scattered sheds, annexes, and incomplete roofs inside Oval C (Estrella del Sur) are also missing from Catastro.
- **Hard negatives for Stage 2 CV (DINOv3 / SAM 2 / VLM):**
  - Plastic greenhouses (*invernaderos*) and circular/rectangular water tanks (*estanques*) sit directly adjacent to dwellings and mimic roofs in color/shape.
- **Future feature ideas (multi-municipality expansion):**
  - **Granadilla de Abona:** Aeropuerto Tenerife Sur Reina Sofía (*servidumbres aeronáuticas* — height infractions require LiDAR DSM-MDT, not 2D orthophoto) and *Reserva Natural Especial de Montaña Roja* (ENP).

---

## 7. Engineering Enabler: Cascading Local Orthophoto Cache & VRT (2026-12-19)

- Live GRAFCAN WMS requests miss the cache on every 1-pixel pan, causing severe QGIS lag.
- Built reusable `src/fetch_ortho_tiles.py` on a fixed `256 m x 256 m` metric grid (`EPSG:32628`, `0.125 m/px`):
  - **84 tiles** fetched in **22.1 s** (`0.1 s` on cache hits).
  - Auto-assembles both per-AOI `EPSG:4083` COG (`86.9 MB`) and multi-tier cascading `grafcan_cascading_cache.vrt` (`addAlpha=True`, RGBA-safe `DEFLATE` external overviews).
  - Full architecture documented in `C:\dev\QGIS-testing\docs\cascading_orthophoto_cache_vrt.md`.

---

## 8. Stale Catastro Use Classifications vs. Ground Reality (`38006A00400277`)

- **Case example:** `fid 1510` (`38006A00400277`).
- Catastro INSPIRE tags the multi-unit parcel as `1_residential` (blending `216 m²` *Agrario* + `471 m²` *Residencial*), yet current aerial imagery shows yard clutter and a storehouse appearance with no parked cars.
- **Presentation talking point:** Catastro is a **fiscal snapshot**, not live land-use verification — which is why aerial vision + contextual reasoning is essential in both directions (missing buildings *and* stale use labels).

---

## 9. Stage 2 Self-Bootstrapped DINOv2 + SAM 2.1 & Dense-Cluster Recovery (2026-12-20)

- **Model & self-bootstrapping:** 2-round positive-unlabeled (PU) linear probe on frozen `facebook/dinov2-with-registers-large` (`3.50 m/patch`, 5-fold CV `ROC-AUC = 0.9995`, `P = 0.9921`, `R = 0.9822`).
- **Multi-threshold layers preserved in `Stage2_Unmapped_Detections.gpkg`:**
  - `sam2_strict_p90`: **191** detections
  - `sam2_balanced_p80`: **566** detections
  - `sam2_loose_p65`: **1,157** detections
- **Dense-cluster pitfall & fix:** The NW informal camping/bungalow park (`38006A00400280`, `16,464 m²`, `p = 0.998`) was initially dropped silently by a `5,000 m²` max blob filter. Preserving `> 1,500 m²` clusters and splitting them via `5x5` local-maxima peak seeds recovered **37** detections in `strict_p90` (**32** verified as `vivienda` totaling **`4,150.1 m²`** by Gemini v3).

---

## 10. Stage 3 VLM Audit, Canary Islands Domain Clues & Local vs. Cloud Benchmark (2026-12-20)

- **Legal habitability reference (*Decreto 117/2006*, Anexo I):** Minimum **`25 m² útiles`** (~`30–32 m²` built) for a new studio dwelling (`12 m²` main room + service zone; `2.50 m` ceiling height). Used as a **soft prior** alongside visual yard context, since informal *chabolas*/caravans can still be occupied below `25 m²`.
- **Key domain & pipeline engineering breakthroughs:**
  1. **Dual-view `896x448` audit cards (`vlm_cards_ctx/`):** `CLOSE-UP` (`+-8 m`, `22–48 m` span) + `CONTEXT` (`+-36 m`, `84–130 m` span) with yellow anchor box. Roof pixels alone cannot separate dwellings from sheds; wide context exposes pools, driveways, cars, palms/grass/parasols vs. scrap yards and banana greenhouses.
  2. **English prompt + 3 collapsed classes + 6 held-out few-shot visual cards (`27, 37` / `92, 165` / `175, 63`):** Added Canary Islands clues — multi-sloped tiled roofs, green-painted flat roofs, solar panels (no refrigeration on storehouses), palms/trees/grass/ornamental vegetation/parasols, and `2–3 m` pools/jacuzzis as context clues rather than standalone classes.
  3. **Deterministic HSV ghost-pool pre-filter (`H 96–128`, `B-G >= 5`, `B-R >= 25`):** Auto-dropped **`5 / 191`** ghost pool-only polygons (`ID 3, 71, 73, 152, 175`) at `0` VLM tokens with `0` green-roof false drops, while scanning a `25 m` ring for `>= 2.5 m²` pools/jacuzzis (`nearby_pool_or_jacuzzi_25m`).
- **Full El Fraile Gemini v3 results (`gemini-3.5-flash-lite`, `191` cards, `74.3 s`, `0` failures, `1,716,773` tokens):**
  - **`vivienda`:** **`67`** (`13,519.5 m²`, median `158.3 m²`) — **`40 / 67` (`59.7%`)** have a `>= 2.5 m²` pool/jacuzzi within `25 m` (`SRPA-1: 61`, `SRPT: 5`, `SRPI: 1`).
  - **`almacen_o_cobertizo`:** **`61`** (`6,844.4 m²`, median `64.2 m²`) — only **`8 / 61` (`13.1%`)** have a pool within `25 m` (**4.5x statistical separation**, quantitatively validating the pool/jacuzzi clue!).
  - **`no_edificacion_fp`:** **`63`** (`7,853.7 m²`, **`33.0%`** FP kill rate: `5` HSV pools + `58` VLM-filtered yards/patios/slabs).
  - **Top unmapped residential parcel:** `38006A00400280` (`32` dwellings, **`4,150.1 m²`**).
- **Local vs. Cloud benchmark (`N = 70` shared overlap + 10-card visual ground truth):**
  - `Qwen2.5-VL-3B` (v1, ES, 1-view): `6m 24s`, over-called `139` dwellings (`18.3%` FP kill), missed yard context (`ID 168`).
  - `Qwen2.5-VL-7B-Instruct` 4-bit NF4 (v3, EN, 2-view, 6-shot on RTX 5070): `10.8 GB` VRAM, `52 °C`, ~`16 s/card` (no KV-cache reuse in `transformers` + `bitsandbytes`); **`60.0%`** 3-class / **`81.4%`** binary agreement with Gemini on `N = 70`, frequently downgrading rural-edge houses to sheds/FPs.
  - `Gemini 3.5 Flash-Lite` (v3, EN, 2-view, 6-shot): **`74.3 s`** for all 191 cards (~15x faster), **`10 / 10`** on the visual diagnostic set.
- **Verified visual case studies for slides (all saved in `vlm_cards_ctx/`):**
  - **`ID 14`** (`167.1 m²`, `38006A00400455`): open unpaved garden/yard between two villas -> Gemini **`no_edificacion_fp`** (correct); Local 7B leaked neighboring red roof -> `vivienda`.
  - **`ID 26`** (`105.5 m²`, `38006A00400280`): pitched terracotta bungalow + green-painted porch + parked car -> Gemini **`vivienda`** (correct); Local 7B said `almacen`, Local 3B v1 said `piscina`.
  - **`ID 93`** (`253.8 m²`, `38006A00400306`): green-painted flat roof (`49.9%` green pixels) + 3 m round above-ground pool (`5.6 m²` detected in 25 m ring) + sun loungers -> Gemini **`vivienda`** (correct); Local 7B said `almacen`.
  - **`ID 128`** (`147.6 m²`): open garden patio with white parasol & palms -> Gemini **`no_edificacion_fp`** (explicitly saw parasol, no roof).
  - **`ID 168`** (`31.7 m²`, `38006A00400431`): narrow weathered container/shed surrounded by scrap & greenhouses -> Gemini **`almacen_o_cobertizo`** (correct); v1 3B said `vivienda`, v3 7B said `no_edificacion_fp`.
  - **`ID 88`** (`20.1 m²`): corrugated garage/canopy straddling a banana-farm track -> Gemini **`almacen_o_cobertizo`** (correct).
- **QGIS deliverable:** All 3 Stage 3 layers (`Stage3_VLM_Gemini_v3_Strict_p90`, `Stage3_VLM_Local7B_v3_Partial`, `Stage3_VLM_Local3B_v1_Strict_p90`) are styled with HTML hover **Map Tips** (embedded dual-view thumbnail + Spanish reasoning + `Roof:`/`Context:` observations) and saved in `Arona.qgs`.

---

## 11. Coastal Corridor ENP Audit & Disguised Agricultural Villas (`2_agriculture` + Pool) (2026-12-21)

- **TODO for final document (3D snapshot reminder):** Capture and embed a **Google Earth 3D snapshot** of **`38001A00400128`** (*Reserva Natural Especial del Barranco del Infierno*, Adeje, `SRPN`) — retrieved directly from DataGrip via PostGIS view `tenerife_coast.v_fraud_agri_with_pool`. Catastro declares this **`492.2 m²`** building as **`2_agriculture`**, yet a **`126.0 m²` swimming pool** sits `9.6 m` away inside a strictly protected natural reserve.
  - Exact Google Earth 3D link: `https://earth.google.com/web/@28.09873687,-16.72390053,154.69126053a,309.05354015d,35y,0h,45.00056634t,0r/data=CgRCAggBOgMKATBCAggA`
- **12-municipality coastal corridor scope (`2.5 km` inland band, Radazul -> Acantilado de Los Gigantes):**
  - `263.4 km²` total (`208.3 km²` `SR*`), `4,678` Catastro buildings in `SR*` (`44` inside ENPs), `2,535` Stage 2 `strict_p90` candidates -> `2,417` queued in `pending_vlm_queue` (`44` inside ENPs).
- **Stage 3 ENP VLM (`gemini-3.5-flash-lite`, `44` cards, `21.6 s`, `0` failures, `407,551` tokens):**
  - **`vivienda`:** `8` (`1,335.7 m²`) — notable hits: `GID 1798` (*Montaña de Guaza*, `357.9 m²` unmapped terracotta-tiled wing extending off a registered building) and `GID 1430` (*Montaña Roja*, `324.8 m²` building with skylights resolved via OSM as *Surfcenter Playa Sur* next to a camper lot).
  - **`almacen_o_cobertizo`:** `17` (`2,137.0 m²`) — OSM context caught historic military ruins (`GID 701`/`924`, *Batería de Artillería de Costa* in Malpaís de Güímar) and `Faro de Rasca` (`GID 1957`).
  - **`no_edificacion_fp`:** `19` (`2,058.5 m²`, `43.2%` FP kill rate).
- **Stage 0b pure-CPU HSV agricultural pool audit (`116.3 s`, `0` GPU, `0` VLM tokens):**
  - Scanned all **`1,579`** Stage 0 `2_agriculture` Catastro buildings (`25 m` land-clipped ring) -> **`420` flagged (`26.6%`)** (`174` `swimming_pool` `10-150 m²`, `233` `small_pool_or_jacuzzi` `2.5-10 m²`, `13` `large_water_basin` `>150 m²`; `741` deduplicated pool polygons).
  - **`5` ENP hits** (all in Adeje): `38001A00400128` (`126.0 m²` pool, Barranco del Infierno), `38001A00400123` (`46.5 m²` pool, Barranco del Infierno), `38001A01100074` (`12.9 m²` pool, Barranco de Erques — classic disguised villa filed as `2_agriculture`), `38001A00400432` (`7.3 m²`, Caldera del Rey), `38001A01100021` (`3.5 m²`, Barranco de Erques).
- **PostGIS Workbench & QGIS integration:**
  - Published `9` spatial tables + `3` views (`v_fraud_agri_with_pool`, `v_enp_confirmed_viviendas`, `v_municipality_scoreboard`) in PostgreSQL/PostGIS `urban_aerial_police.tenerife_coast` (`EPSG:4083`, GiST indexes), queried from DataGrip.
  - Regional QGIS project `coastal_corridor/SouthTenerife_Coast.qgs` includes feature counts, Tenerife `EENNPP` Natural Reserves layer, `GRAFCAN_Callejero_POI_Overlay`, `40` Spatial Bookmarks (`Ctrl+7`), and 1-click **Open in Google Earth 3D** Actions.
  - Fixed live IDECanarias deep links (`https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=...&lng=...&zoom=19&mklat=...&mklng=...`) across all scripts, GeoPackages, reports, and PostGIS tables.


---

## 12. Reversed ENP Vacation-Home Audit, Official CEE Registry & Non-VV `SRXX` Classification (2026-12-23)

- **Master close-out summary:** `MASTER_AUDIT_SUMMARY.md` (unifies Direct + Reverse findings, `10` verified ENP cases, PostGIS inventory, and close-out readiness checklist).
- **Reversed workflow (`src/enp_reverse_vacation_audit.py`):** Audited **100%** of all **18 coastal corridor ENPs** (using full municipal Catastro + SIPU CLA, `96` deduplicated `200 m` search circles; *Corona Forestal* excluded at `0.0%` coastal; *Teno* clipped to Santiago del Teide).
  - **`11` ENPs 100% clean (`0` hits)**; **`63` raw entities** across `7` ENPs -> visually filtered down to **`7` verified ENP/SR cases**, **`33` urban-edge overlaps (`SUC`/`SUSNO`)**, and **`23` misplaced pins** (all `6` *Caldera del Rey* hits = banana sheds/rim-road drift; `14` *Montaña de Guaza* slope geocoder drifts; `3` empty roads/cliffs).
- **Two major new pool-free post-1994 breakthroughs (invisible to the forward pipeline):**
  1. **Casa Martin (`38006A00200020`, `37.8 m` from Montaña de Guaza, `SRPA-1`, `1995`, `675 m²`):** Active Booking.com listing with **0 official VV registration** and **0 official CEEs**; May 2026 Street View shows unplastered raw concrete blocks, peeling plaster, and rubble (`enp_vv_reportajes/pdf/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf`).
  2. **Tenplata / Templata (`38001A01100082`, Barranco de Erques, `SRPN`, `2002`, `108 m² VIVIENDA` in `2_agriculture`):** Side-by-side Google Maps photo vs. June 2026 Street View proves the advertised house is `38001A01100082` (`2002`, **0 CEEs**, plus unmapped corrugated-metal porch), while official VV `A-38-4-0003832` and CEE `#398765` (rating **`G`**, `C/ Pasos Largos 10`) are registered on adjacent `38001A01100096` (`1989`) (`enp_vv_reportajes/pdf/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf`).
  3. **Jardines de Ifonche (`002400200CS31C`, `8.7 m` from Barranco del Infierno, `SRPN`, `1900`, `174 m²`):** Renovated volcanic cave-house rooms (`jardinesdeifonche.com`) with **0 hits** in VV, **0 hits** in *Extrahoteleros (Casas Rurales)*, and **0 CEEs**.
  4. **Independent convergence:** Reverse pipeline independently flagged `Vrbo Property` (`38001A00400124`) `55 m` from forward-pipeline Case #1 (*Hacienda Barranco del Infierno*, `38001A00400128`), and `Camping Montaña Roja` (`38017A00200083`, `2000`, `0` CEEs).
- **Official Canarias CEE Registry (`rcee_canarias.csv`, `402,363` records / `166,869` Tenerife CEEs):** **8/8** flagged/unregistered ENP cases (Direct + Reverse) have **`0` CEEs**, while **3/3** compliant/older parcels (`38001A01100096`, `002000400CS21E`, `38001A01100444`) hold active registered CEEs (`G`, `E`, `D`).
- **Non-VV Extrahoteleros + Hoteleros classified by `SRXX` (`src/classify_novv_lodging_by_cla.py`):** `662` geocoded Tenerife establishments -> **`45` on Suelo Rústico (`SR*`)** (`25` `SRAR`, `11` `SRPA`, `3` `SRPP`, `2` `SRPN`, `2` `SRPT`, `1` `SRPC`, `1` `SRPI`; `37` *Casas Rurales*, `5` *Hoteles Rurales*, `3` other) and **`21` inside Tenerife ENPs** (`tenerife_coast.alojamientos_turisticos_novv` + `SouthTenerife_Coast.qgs`).
