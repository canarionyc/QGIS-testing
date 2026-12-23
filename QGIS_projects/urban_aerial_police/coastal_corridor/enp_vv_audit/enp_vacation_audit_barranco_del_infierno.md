# Reversed ENP Vacation-Home Audit: Barranco del Infierno

Generated: `2026-12-23 04:05 UTC` | Total entities: **2**

| # | ENP | Status | Name | Dist ENP | CLA | REFCAT (Dist) | Use / OVC | Year (Cluster) | Flags | Risk | Media |
|---:|:---|:---|:---|---:|:---|:---|:---|---:|:---|---:|:---|
| 1 | Barranco del Infierno | `shadow_unregistered` | **Vrbo Property** | 0.0 m | `SRPN` | `38001A00400124` (None m) | `-` / `Agrario` | 2000 | ENP_CORE, SHADOW_VV, AGRI_DISGUISE, POST_1994 | **90** | - |
| 2 | Barranco del Infierno | `shadow_unregistered` | **Jardines de Ifonche** | 8.7 m | `SRPN` | `002400200CS31C` (16.1 m) | `1_residential` / `Residencial` | 1900 | SHADOW_VV | **35** | SV(2026-04), Photos(2) |

## Detailed Findings

### #1 — Vrbo Property (`shadow_unregistered` | Risk `90`)
- **ENP:** Barranco del Infierno (`T-8`, Reserva Natural Especial) | Dist: `0.0 m` | Coords: `28.0978794, -16.7241402`
- **CLA Zoning:** `SRPN` (Suelo Rústico de Protección Natural) | Municipality: Adeje
- **Catastro Parcel:** `38001A00400124` (`nearest_parcel`, dist `2.7 m`, area `4299.9 m2`)
- **Primary Building:** `38001A00400124` (dist `None m`, use `-`, year `2000`, footprint `None m2`)
- **Nearby Buildings (<=35 m):** `-`
- **Catastro OVC:** `Agrario` | built `480 m2` | addr `Polígono 4 Parcela 124 FAÑABE. ADEJE (S.C. TENERIFE)` | `lcons`: `AGRARIO(480m2,p)`
- **Official VV Registry:** `NONE` | `-` | `-` | plazas `-` | match dist `None` m (sim `None`)
- **Google Maps:** https://maps.google.com/?cid=14503706685698172856&g_mp=Cilnb29nbGUubWFwcy5wbGFjZXMudjEuUGxhY2VzLlNlYXJjaE5lYXJieRACGAQgAA | Website: https://www.bluepillow.com/search/63973960fc70cceab618c8d4?dest=bpex&cat=Apartment&p_id=5991b453a064b11604615f45&language=en
- **Forward Pipeline Check:** Stage 2 hits (`40 m`): `0` (max `0.0 m2`) | AgriPool hit: `False` (`0.0 m2`)
- **Media:** Street View `ZERO_RESULTS` (``, `None m`) -> `-` | Places photos: `0` | CEE Visual Check: **`NO_EXTERIOR_MEDIA`**
- **Visual Review Note:** -
- **Merged Google Maps Pins:** `1` | Alt pins: `-`
- **Links:** [IDECanarias](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.097879&lng=-16.724140&zoom=19&mklat=28.097879&mklng=-16.724140) | [Google Earth 3D](https://earth.google.com/web/@28.097879,-16.724140,150a,260d,35y,0h,45t,0r) | [Catastro](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=38001A00400124)

### #2 — Jardines de Ifonche (`shadow_unregistered` | Risk `35`)
- **ENP:** Barranco del Infierno (`T-8`, Reserva Natural Especial) | Dist: `8.7 m` | Coords: `28.1304255, -16.6923575`
- **CLA Zoning:** `SRPN` (Suelo Rústico de Protección Natural) | Municipality: Adeje
- **Catastro Parcel:** `002400200CS31C` (`inside_parcel`, dist `0.0 m`, area `24.1 m2`)
- **Primary Building:** `002400200CS31C` (dist `16.1 m`, use `1_residential`, year `1900`, footprint `148.7 m2`)
- **Nearby Buildings (<=35 m):** `002400200CS31C(16.1m,Residencial,1900,148.7m2)`
- **Catastro OVC:** `Residencial` | built `174 m2` | addr `DS LOMO HIGUERA 8 38615 ADEJE (IFONCHE BENITEZ) (S.C. TENERIFE)` | `lcons`: `VIVIENDA(113m2,p00); ALMACEN(36m2,p00); SOPORT. 50%(13m2,p00); SOPORT. 50%(12m2,p00)`
- **Official VV Registry:** `NONE` | `-` | `-` | plazas `-` | match dist `None` m (sim `None`)
- **Google Maps:** https://maps.google.com/?cid=12721853118607598192&g_mp=Cilnb29nbGUubWFwcy5wbGFjZXMudjEuUGxhY2VzLlNlYXJjaE5lYXJieRACGAQgAA | Website: https://www.jardinesdeifonche.com/
- **Forward Pipeline Check:** Stage 2 hits (`40 m`): `0` (max `0.0 m2`) | AgriPool hit: `False` (`0.0 m2`)
- **Media:** Street View `OK` (`2026-04`, `23.7 m`) -> `C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\enp_vv_audit\media\barranco_del_infierno\barranco_del_infierno_01_jardines_de_ifonche_sv.jpg` | Places photos: `2` | CEE Visual Check: **`PENDING_VISUAL_REVIEW`**
- **Visual Review Note:** -
- **Merged Google Maps Pins:** `1` | Alt pins: `-`
- **Links:** [IDECanarias](https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat=28.130426&lng=-16.692357&zoom=19&mklat=28.130426&mklng=-16.692357) | [Google Earth 3D](https://earth.google.com/web/@28.130426,-16.692357,150a,260d,35y,0h,45t,0r) | [Catastro](https://www1.sedecatastro.gob.es/Cartografia/mapa.aspx?refcat=002400200CS31C)
