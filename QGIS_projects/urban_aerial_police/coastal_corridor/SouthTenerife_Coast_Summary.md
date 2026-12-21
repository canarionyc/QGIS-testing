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

| Municipality | Parcel RC | Pending Candidates | Total Area (m²) | Zone | Jump |
| :--- | :--- | ---: | ---: | :--- | :--- |
| Granadilla de Abona | `001100100CS40D` | 46 | 5359 | `SRPI` | [Maps](https://maps.google.com/?q=28.048480,-16.573188&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.048480,-16.573188,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.048480&lng=-16.573188&zoom=19&mklat=28.048480&mklng=-16.573188) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=001100100CS40D) |
| Arico | `38005A00600410` | 37 | 7956 | `SRPT-2` | [Maps](https://maps.google.com/?q=28.145775,-16.436511&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.145775,-16.436511,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.145775&lng=-16.436511&zoom=19&mklat=28.145775&mklng=-16.436511) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38005A00600410) |
| Arona | `38006A00400280` | 31 | 2669 | `SRPT` | [Maps](https://maps.google.com/?q=28.028549,-16.662759&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.028549,-16.662759,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.028549&lng=-16.662759&zoom=19&mklat=28.028549&mklng=-16.662759) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38006A00400280) |
| Granadilla de Abona | `001107100CS40D` | 19 | 1102 | `SRPI` | [Maps](https://maps.google.com/?q=28.047683,-16.578948&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.047683,-16.578948,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.047683&lng=-16.578948&zoom=19&mklat=28.047683&mklng=-16.578948) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=001107100CS40D) |
| Granadilla de Abona | `001101400CS40D` | 15 | 1064 | `SRPI` | [Maps](https://maps.google.com/?q=28.049415,-16.576607&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.049415,-16.576607,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.049415&lng=-16.576607&zoom=19&mklat=28.049415&mklng=-16.576607) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=001101400CS40D) |
| Arico | `38005A00900008` | 13 | 2187 | `SRPM` | [Maps](https://maps.google.com/?q=28.118984,-16.482508&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.118984,-16.482508,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.118984&lng=-16.482508&zoom=19&mklat=28.118984&mklng=-16.482508) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38005A00900008) |
| Arico | `38005A00700239` | 12 | 819 | `SRPP-2` | [Maps](https://maps.google.com/?q=28.146569,-16.461865&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.146569,-16.461865,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.146569&lng=-16.461865&zoom=19&mklat=28.146569&mklng=-16.461865) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38005A00700239) |
| Adeje | `6615026CS2160N` | 11 | 751 | `SRPT-1` | [Maps](https://maps.google.com/?q=28.113917,-16.772374&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.113917,-16.772374,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.113917&lng=-16.772374&zoom=19&mklat=28.113917&mklng=-16.772374) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=6615026CS2160N) |
| Granadilla de Abona | `001101300CS40D` | 10 | 351 | `SRPI` | [Maps](https://maps.google.com/?q=28.048876,-16.578936&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.048876,-16.578936,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.048876&lng=-16.578936&zoom=19&mklat=28.048876&mklng=-16.578936) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=001101300CS40D) |
| Guimar | `38020A01300183` | 10 | 973 | `SRPM` | [Maps](https://maps.google.com/?q=28.299044,-16.390934&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.299044,-16.390934,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.299044&lng=-16.390934&zoom=19&mklat=28.299044&mklng=-16.390934) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38020A01300183) |
| Arona | `38006A00100191` | 10 | 592 | `SRPT` | [Maps](https://maps.google.com/?q=28.060647,-16.695268&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.060647,-16.695268,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.060647&lng=-16.695268&zoom=19&mklat=28.060647&mklng=-16.695268) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38006A00100191) |
| Guia de Isora | `38019A00300332` | 8 | 1416 | `SRPA-3` | [Maps](https://maps.google.com/?q=28.197655,-16.818933&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.197655,-16.818933,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.197655&lng=-16.818933&zoom=19&mklat=28.197655&mklng=-16.818933) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38019A00300332) |
| Fasnia | `38012A00100157` | 8 | 1360 | `SRPI-1` | [Maps](https://maps.google.com/?q=28.216913,-16.426153&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.216913,-16.426153,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.216913&lng=-16.426153&zoom=19&mklat=28.216913&mklng=-16.426153) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38012A00100157) |
| Guimar | `38020A01400042` | 8 | 1067 | `SRPA-1` | [Maps](https://maps.google.com/?q=28.307572,-16.382034&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.307572,-16.382034,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.307572&lng=-16.382034&zoom=19&mklat=28.307572&mklng=-16.382034) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38020A01400042) |
| Arico | `38005A00800435` | 7 | 1102 | `SRPA-2` | [Maps](https://maps.google.com/?q=28.134762,-16.480724&t=k&z=19) \| [GE 3D](https://earth.google.com/web/@28.134762,-16.480724,100a,220d,35y,0h,45t,0r) \| [IDECan](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.134762&lng=-16.480724&zoom=19&mklat=28.134762&mklng=-16.480724) \| [Cat](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38005A00800435) |

## Master Outputs Ready for QGIS & Tomorrow's Stage 3
- `coastal_corridor/SouthTenerife_Coast_Stage0_Audit.gpkg` (`coastal_zones_2500m`, `cla_coastal_sr`, `sr_buildings_flagged`, `informal_parcelations`)
- `coastal_corridor/SouthTenerife_Coast_Stage2_Candidates.gpkg` (`sam2_candidates_p90`, `pending_vlm_queue`, `dino_blobs_p90`)
- `H:\My Drive\Programming & GIS\GIS & Mapping\data\ortho_cache\grafcan_cascading_cache.vrt` (all coastal tiles merged)
