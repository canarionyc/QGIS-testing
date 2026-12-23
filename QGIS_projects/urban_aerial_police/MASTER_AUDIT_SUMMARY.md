# Urban Aerial Police — Master Audit Summary (Direct + Reverse Workflows)

**Date:** `2026-12-23` | **Scope:** South & West Tenerife Coastal Corridor (`12` municipalities, Radazul -> Acantilado de Los Gigantes, `263.4 km²` total / `208.3 km²` `SR*`) + **100%** of all `18` coastal corridor Protected Natural Areas (`EENNPP`).

---

## 1. Executive Synthesis: Why Both Pipelines Matter

| Pipeline | Direction | Strength | Blind Spot Solved by Companion |
| :--- | :--- | :--- | :--- |
| **Direct (Forward)** | Orthophoto + Catastro `2_agriculture` -> Unmapped buildings (DINOv2/SAM 2.1 + VLM) & HSV swimming pools -> Tourism check | Catches **unmapped extensions** (*Montaña de Guaza* `358 m²` wing) and **disguised agricultural villas with pools** (*Hacienda Barranco del Infierno* `636 m²` + `126 m²` pool) even with zero online ads | Misses pool-free houses already mapped in Catastro (*Tenplata*, *Casa Martin*, *Jardines de Ifonche*) and suffers `150 m` proximity false positives |
| **Reverse (Tourism-First)** | Official VV + Extrahoteleros/Hoteleros + Google Maps Places (`lodging`) -> Exact `CLA` + Catastro Parcel/OVC + Official Canarias **CEE Registry** + Street View QC | Catches **pool-free post-1994 holiday homes** (`Casa Martin` `1995`, `Tenplata` `2002`) and proves **missing official CEEs** (`0` hits in `402,363` Canarias CEEs) while filtering `56` urban-edge / misplaced-pin false positives | Only sees properties with tourism registry records or online listings; misses private non-rented villas |

**Convergence proof:** Both pipelines independently flagged **Hacienda Barranco del Infierno** (`38001A00400128` + gate Vrbo listing `38001A00400124`).

---

## 2. Master Unified ENP Case Table (`10` Unique Verified Properties)

All `10` verified ENP / ENP-border cases across both pipelines, cross-checked against Catastro OVC, Registro General Turístico de Canarias (VV + Extrahoteleros + Hoteleros), and the official **Registro de Certificados de Eficiencia Energética de Canarias (`rcee_canarias.csv`, `402,363` records)**:

| # | Pipeline | Protected Area (ENP) | Property / Case | CLA | Verified REFCAT | Year | Tourism Status | Official CEE | PDF Dossier | Core Finding |
|---:|:---|:---|:---|:---|:---|---:|:---|:---|:---|:---|
| **1** | **BOTH** | **Barranco del Infierno** *(RNE, `0 m`)* | **Hacienda Lomo Cardón / Vrbo Property** | `SRPN` | `38001A00400128` *(Vrbo pin `00124`)* | 1988 *(pin 2000)* | **Shadow VV** (Vrbo, `0` VV) | **NO (`0`)** | **DONE** (`01_38001A00400128`) | `2_agriculture` hiding `636 m² VIVIENDA` (`452` + `184 m²` walk-out `-1`) + `126 m²` pool |
| **2** | **REVERSE** | **Montaña de Guaza** *(MN, `37.8 m`)* | **Casa Martin** *(Booking.com)* | `SRPA-1` | `38006A00200020` | **1995** *(post-94)* | **Shadow VV** (Booking, `0` VV) | **NO (`0`)** | **DONE** (`02_38006A00200020`) | `675 m²` compound; May 2026 Street View confirms **unplastered concrete blocks**, peeling walls, rubble |
| **3** | **REVERSE** | **Barranco de Erques** *(PP, `0 m`)* | **Tenplata / Templata** | `SRPN` | `38001A01100082` *(pin near `00096`)* | **2002** *(post-94)* | Registered (`A-38-4-0003832`) & `4` OTA pins | **NO (`0`)** *(P.96: `G`)* | **DONE** (`01_38001A01100082`) | Photo-matched `2002` house (`2_agriculture` / `108 m² VIVIENDA`) + unmapped metal porch; VV & CEE `#398765` (`G`) registered on adjacent Parcel 96 |
| **4** | **DIRECT** | **Barranco del Infierno** *(RNE, `0 m`)* | **Villa Diana** *(Lomo Cardón)* | `SRPN` | `38001A00400123` | 1987 | Listed & `5` nearby VVs | **NO (`0`)** | **DONE** (`02_38001A00400123`) | `2_agriculture` hiding `344 m² VIVIENDA` + `46.5 m²` pool behind high stone wall + barrier gate |
| **5** | **DIRECT** | **Montaña de Guaza** *(MN, `0 m`)* | **Unmapped Wing (Palm-Mar Plateau)** | `SRPN-1` | `38006A00200016` | 1990 *(+wing)* | None | **NO (`0`)** | **DONE** (`04_38006A00200016`) | `117 m²` mapped core + **`358 m²` unmapped terracotta-tiled wing** (`GID 1798`) |
| **6** | **DIRECT** | **Barranco de Erques** *(PP, `0 m`)* | **Finca Residencial con Piscina** | `SRPN` | `38001A01100074` | 1993 | None | **NO (`0`)** | **DONE** (`03_38001A01100074`) | `2_agriculture` hiding `65 m² VIVIENDA` + `31 m² DEPORTIVO` (`12.9 m²` HSV pool) |
| **7** | **REVERSE** | **Montaña Roja** *(RNE, `0 m`)* | **Camping Montaña Roja / La Tejita OTA** | `SRPN` | `38017A00200083` | **2000** *(post-94)* | **Shadow VV** (Despegar, `0` VV) | **NO (`0`)** | Summary only | `40,000 m²` `2_agriculture` (`OCIO HOSTEL. 116 m²` + bungalows + pool); verify if OTA pin targets camping or adjacent apartments |
| **8** | **REVERSE** | **Barranco del Infierno** *(RNE, `8.7 m`)* | **Jardines de Ifonche** | `SRPN` | `002400200CS31C` | 1900 | **Shadow VV** (`0` VV & `0` *Casa Rural*) | **NO (`0`)** | Summary only | Renovated volcanic cave-house rooms (`174 m²`, `jardinesdeifonche.com`) with `0` registry hits in VV or *Extrahoteleros* |
| **9** | **REVERSE** | **Barranco de Erques** *(PP, `0 m`)* | **Gestión Inmob. Elodiaz S.L.** | `SRPN` | `002000400CS21E` | 1981 | Registered VV (`VV-38-4-0095936`) | **YES (`E`)** | Summary only | Compliant pre-1994 2-unit residential building (`328 m²`); 2 active CEEs (`#355913`, `2024–2034`) |
| **10** | **REVERSE** | **Barranco de Erques** *(PP, `42.6 m` out)* | **VV `A-38-4-0009267`** (`C/ La Pedrera 40`) | `SRPT-1` | `38001A01100444` | 1999 | Registered VV (`A-38-4-0009267`) | **YES (`D`)** | Summary only | Compliant finished residence (`274 m²`) outside ENP; active CEE `#204056` (`2019–2029`) |

**Key statistical headline:** **100% (`8/8`)** of flagged / unregistered ENP cases have **`0` official CEEs** in the Gobierno de Canarias registry, whereas **100% (`3/3`)** of the compliant/registered parcels (`38001A01100096`, `002000400CS21E`, `38001A01100444`) hold active registered CEEs (`G`, `E`, `D`).

---

## 3. Regional Corridor & PostGIS Workbench Metrics (Live `urban_aerial_police.tenerife_coast`)

| Dataset / Table | Live Rows | Key Audit Result |
| :--- | ---: | :--- |
| `coastal_zones` | `12` | 12 South & West Tenerife coastal municipalities (`263.4 km²`, `208.3 km²` `SR*`) |
| `cla_coastal_sr` | `1,089` | Collapsed SIPU *Suelo Rústico* zoning polygons (`EPSG:4083`) |
| `catastro_sr_buildings` | `4,678` | Registered Catastro buildings on coastal `SR*` (with year & era band) |
| `agri_pool_suspects` / `agri_nearby_pools` | `420` / `741` | `26.6%` of `1,579` coastal `2_agriculture` buildings have a blue pool within `25 m` (`174` full swimming pools; `5` inside ENPs) |
| `stage2_candidates_p90` / `stage2_pending_vlm` | `2,535` / `2,417` | DINOv2 + SAM 2.1 unmapped footprint detections across the 12 municipalities |
| `stage3_enp_vlm` | `44` | Gemini v3 visual audit of all 44 ENP Stage 2 detections: `8` `vivienda`, `17` `almacen_o_cobertizo`, `19` FPs |
| `enp_vacation_audit` *(Reverse, 18 ENPs)* | `63` | `11` ENPs clean (`0` hits); `7` verified ENP/SR cases, `33` urban-edge overlaps (`SUC`/`SUSNO`), `23` misplaced pins visually discarded |
| `viviendas_vacacionales` | `30,416` | Official Gobierno de Canarias VV registry (`208` inside Tenerife ENPs, `176` on coastal `SR*`) |
| `alojamientos_turisticos_novv` | `662` | Geocoded Tenerife *Extrahoteleros (non-VV)* + *Hoteleros* classified by `SRXX`: **`45` on `SR*`** (`25` `SRAR`, `11` `SRPA`, `3` `SRPP`, `2` `SRPN`, `2` `SRPT`, `1` `SRPC`, `1` `SRPI`; `37` *Casas Rurales*, `5` *Hoteles Rurales*, `3` other) & **`21` inside Tenerife ENPs** |
| `eennpp_tenerife` | `43` | All Tenerife Protected Natural Areas (`18` audited in coastal corridor) |

**PostGIS Views (`4`):** `v_fraud_agri_with_pool`, `v_enp_confirmed_viviendas`, `v_municipality_scoreboard`, **`v_master_enp_cases`** (new unified Direct + Reverse view).

---

## 4. Close-Out Readiness Checklist ("If We Close the Report Today")

### Complete & Ready to Deliver
- [x] **End-to-end Direct Pipeline** (Stage 0 -> Stage 0b HSV Pools -> Stage 2 DINOv2/SAM -> Stage 3 Gemini v3 VLM on all 44 ENP candidates)
- [x] **End-to-end Reverse Pipeline** across all **18 coastal corridor ENPs** (`96` search circles, OTA deduplication, Catastro OVC multi-unit parsing, Street View + Places photo QC)
- [x] **Official Gobierno de Canarias CEE Registry Cross-Check** (`rcee_canarias.csv`, `402,363` records / `166,869` Tenerife CEEs) wired into PostGIS, QGIS, and PDFs
- [x] **Complete Non-VV Tourism Land-Class Join (`SRXX`)** combining *Extrahoteleros (sin VV)* + *Hoteleros* (`662` Tenerife rows -> `45` on `SR*`, `21` in ENPs)
- [x] **PostGIS Workbench** (`urban_aerial_police.tenerife_coast`, `12` tables + `4` views) & **QGIS Master Project** ([SouthTenerife_Coast.qgs](coastal_corridor/SouthTenerife_Coast.qgs), `47` Spatial Bookmarks, 1-click Google Earth 3D actions)
- [x] **Publication-Grade Spanish A4 PDFs (zero tech jargon):**
  - Direct set (`enp_44_reportajes/pdf/`): `01_38001A00400128`, `02_38001A00400123`, `03_38001A01100074`, `04_38006A00200016`
  - Reverse set (`enp_vv_reportajes/pdf/`): `01_38001A01100082_Tenplata`, `02_38006A00200020_Casa_Martin`, `Informe_Piloto_Barranco_de_Erques`, `Informe_Corredor_18_EENNPP`

### Optional Remaining Work (Pick Only What Adds Value Before Closing)
1. **Corridor-wide CEE compliance rate on the `420` `agri_pool_suspects`** (`~5 s`, `$0`, pure local join against `rcee_tenerife_index.csv` — strong headline stat for the final presentation!).
2. **Individual PDF dossier for *Jardines de Ifonche*** (`002400200CS31C`) — only if you want a 3rd reverse-pipeline PDF showcasing a boutique cave-house operating without VV or *Casa Rural* registration.
3. **Final Presentation Deck / Web Progress Update** — refresh GitHub Pages (`src/export_web_progress.py`) and assemble slides from `PRESENTATION_NOTES.md` + this master summary.
4. **Deferred / Out of Scope for v1 Close-Out:** Running Stage 3 VLM on the `2,417` non-ENP `stage2_pending_vlm` detections and downloading North Tenerife municipal SIPU `CLA.shp` files (`234` unclassified northern non-VV lodgings).
