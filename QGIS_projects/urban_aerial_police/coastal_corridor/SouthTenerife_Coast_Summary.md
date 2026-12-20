# South & West Tenerife Coastal Corridor — Overnight Audit Summary

Generated: `2026-12-20 18:06 UTC` · Band: **2.5 km inland from coastline** · Municipalities: **12** (`Radazul` -> `Acantilado de Los Gigantes`).
Stage 3 visual classification is intentionally left queued (`pending_vlm_queue`) for tomorrow.

## Totals Across All 12 Coastal Zones
- **Coastal area scanned:** `263.4 km²` (`Suelo Rústico SR*`: **`208.3 km²`**)
- **Stage 0 (Catastro in SR*):** **`4678`** buildings (**`2663`** `1_residential`, **`44`** inside Protected Natural Areas, **`1`** informal parcelation *fincas* `>3,000 m²`)
- **Stage 1 (GRAFCAN Ortho Cache):** **`5122`** coastal tiles (`256×256 m @ 0.125 m/px`) cached & linked into cascading VRT
- **Stage 2 (Unmapped Candidates `strict_p90`):** **`2535`** total -> **`2417`** queued for tomorrow's VLM (`61` auto-tagged `ampliacion_o_solape_catastro > 50 m²`, `57` auto-dropped HSV ghost pools, **`44`** inside ENP, **`785`** with a pool/jacuzzi within 25 m)

## Municipality-by-Municipality Scoreboard

| Code | Municipality | Coast km² | SR km² | S0 SR Blds (Res) | S0 ENP | Inf. Parc | Tiles | S2 Total | Pending VLM | Ov>50m² | HSV Pool | S2 ENP |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `38032` | El Rosario | 9.2 | 5.1 | 358 (284) | 0 | 0 | 192 | 116 | **114** | 2 | 0 | 0 |
| `38011` | Candelaria | 19.8 | 13.4 | 872 (537) | 0 | 0 | 385 | 435 | **402** | 13 | 20 | 0 |
| `38004` | Arafo | 3.6 | 2.3 | 190 (63) | 0 | 0 | 87 | 43 | **42** | 0 | 1 | 0 |
| `38020` | Guimar | 28.9 | 29.1 | 907 (638) | 0 | 1 | 547 | 494 | **471** | 9 | 14 | 5 |
| `38012` | Fasnia | 11.0 | 11.3 | 101 (12) | 0 | 0 | 228 | 97 | **95** | 2 | 0 | 0 |
| `38005` | Arico | 34.0 | 31.8 | 197 (116) | 1 | 0 | 650 | 242 | **237** | 3 | 2 | 0 |
| `38017` | Granadilla de Abona | 38.3 | 31.1 | 145 (12) | 2 | 0 | 725 | 289 | **281** | 6 | 2 | 11 |
| `38035` | San Miguel de Abona | 10.7 | 6.9 | 18 (2) | 0 | 0 | 219 | 17 | **17** | 0 | 0 | 0 |
| `38006` | Arona | 35.3 | 23.0 | 621 (511) | 4 | 0 | 673 | 265 | **243** | 16 | 6 | 12 |
| `38001` | Adeje | 32.4 | 18.9 | 308 (76) | 37 | 0 | 622 | 184 | **178** | 4 | 2 | 16 |
| `38019` | Guia de Isora | 25.5 | 22.4 | 735 (244) | 0 | 0 | 497 | 217 | **212** | 3 | 2 | 0 |
| `38040` | Santiago del Teide | 14.7 | 13.2 | 226 (168) | 0 | 0 | 297 | 136 | **125** | 3 | 8 | 0 |
| **ALL** | **TOTAL (12)** | **263.4** | **208.3** | **4678 (2663)** | **44** | **1** | **5122** | **2535** | **2417** | **61** | **57** | **44** |

## Top Unmapped Candidate Parcels (`pending_vlm` Queue)

| Municipality | Parcel RC | Pending Candidates | Total Area (m²) | Zone |
| :--- | :--- | ---: | ---: | :--- |
| Granadilla de Abona | `001100100CS40D` | 46 | 5359 | `SRPI` |
| Arico | `38005A00600410` | 37 | 7956 | `SRPT-2` |
| Arona | `38006A00400280` | 31 | 2669 | `SRPT` |
| Granadilla de Abona | `001107100CS40D` | 19 | 1102 | `SRPI` |
| Granadilla de Abona | `001101400CS40D` | 15 | 1064 | `SRPI` |
| Arico | `38005A00900008` | 13 | 2187 | `SRPM` |
| Arico | `38005A00700239` | 12 | 819 | `SRPP-2` |
| Adeje | `6615026CS2160N` | 11 | 751 | `SRPT-1` |
| Granadilla de Abona | `001101300CS40D` | 10 | 351 | `SRPI` |
| Guimar | `38020A01300183` | 10 | 973 | `SRPM` |
| Arona | `38006A00100191` | 10 | 592 | `SRPT` |
| Guia de Isora | `38019A00300332` | 8 | 1416 | `SRPA-3` |
| Fasnia | `38012A00100157` | 8 | 1360 | `SRPI-1` |
| Guimar | `38020A01400042` | 8 | 1067 | `SRPA-1` |
| Arico | `38005A00800435` | 7 | 1102 | `SRPA-2` |

## Master Outputs Ready for QGIS & Tomorrow's Stage 3
- `coastal_corridor/SouthTenerife_Coast_Stage0_Audit.gpkg` (`coastal_zones_2500m`, `cla_coastal_sr`, `sr_buildings_flagged`, `informal_parcelations`)
- `coastal_corridor/SouthTenerife_Coast_Stage2_Candidates.gpkg` (`sam2_candidates_p90`, `pending_vlm_queue`, `dino_blobs_p90`)
- `H:\My Drive\Programming & GIS\GIS & Mapping\data\ortho_cache\grafcan_cascading_cache.vrt` (all coastal tiles merged)
