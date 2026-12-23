# Protected Natural Areas (EENNPP) - Deterministic 44-Building Audit Report

Generated: `2026-12-22 05:06 UTC` | Scope: **`44`** Catastro buildings inside Tenerife Coastal EENNPP (`100%` deterministic — zero VLM calls).

## Executive Findings
- **Construction era (`Catastro beginning`):** `pre_1994`: **`29`** | `1994_2016`: **`14`** | `post_2017`: **`0`** | `unknown`: `1`
- **Hidden residential discrepancy (INSPIRE `2_agriculture` vs. OVC `VIVIENDA`):** **`18`** of `36` agricultural ENP buildings
- **HSV swimming pool detected within `25 m`:** **`5`** buildings
- **Official Canarias *Vivienda Vacacional* match (`<=150 m`):** **`11`** buildings
- **Google Places API (New) `lodging` match (`<=200 m`):** **`21`** buildings
- **Unmapped Stage 2/3 extension on same RC:** **`8`** buildings

## Data Sources Used (Airbnb / Booking / Vrbo Alternative)
- **Spanish Catastro OVC (`Consulta_DNPRC`):** exact taxed unit breakdown (`VIVIENDA`, `DEPORTIVO`, `AGRARIO`) and construction year.
- **Gobierno de Canarias Open Data (`datos.canarias.es`):** official *Registro General Turistico* CSV of licensed *Viviendas Vacacionales* (replaces restricted Airbnb/Booking/Vrbo APIs for legal registry cross-checks).
- **Google Maps Places API (New) (`MAPS_DEMO_KEY`):** detects indexed `Vrbo Property` / `lodging` / commercial listings within `200 m`.
- **3D Oblique Renders:** `180 m x 180 m` GRAFCAN `0.125 m/px` orthophoto draped on AWS Terrarium `z=14` DEM (`1.0x` true scale) with extruded INSPIRE `BuildingPart` wireframes.

## Full Index of All 44 ENP Building Dossiers

| REFCAT | ENP | Mun. | Built | INSPIRE | OVC Viv m2 | OVC/HSV Pool | VV | Places Lodging | 3D |
| :--- | :--- | :--- | ---: | :--- | ---: | ---: | ---: | :--- | :--- |
| [`38001A00400433`](enp_44_dossiers/38001A00400433.md) | Caldera del Rey | Adeje | 1970 | `2_agriculture` | **85** | 0 / 0.0 | 0 | Finca La Caldera | [3D](enp_44_dossiers/img_3d/38001A00400433_3d.jpg) |
| [`38001A01100096`](enp_44_dossiers/38001A01100096.md) | Barranco de Erques | Adeje | 1989 | `2_agriculture` | **101** | 0 / 0.0 | 1 | Tenplata | [3D](enp_44_dossiers/img_3d/38001A01100096_3d.jpg) |
| [`38001A01100082`](enp_44_dossiers/38001A01100082.md) | Barranco de Erques | Adeje | 2002 | `2_agriculture` | **108** | 0 / 0.0 | 1 | Tenplata | [3D](enp_44_dossiers/img_3d/38001A01100082_3d.jpg) |
| [`38001A01100599`](enp_44_dossiers/38001A01100599.md) | Barranco de Erques | Adeje | 2006 | `2_agriculture` | **69** | 0 / 0.0 | 1 | Tenplata | [3D](enp_44_dossiers/img_3d/38001A01100599_3d.jpg) |
| [`38001A00400123`](enp_44_dossiers/38001A00400123.md) | Barranco del Infierno | Adeje | 1987 | `2_agriculture` | **344** | 67 / 46.5 | 5 | The New Villa Diana by Nolan Group | [3D](enp_44_dossiers/img_3d/38001A00400123_3d.jpg) |
| [`38001A00400122`](enp_44_dossiers/38001A00400122.md) | Barranco del Infierno | Adeje | 1970 | `2_agriculture` | **116** | 0 / 0.0 | 5 | Brisas del Mar | [3D](enp_44_dossiers/img_3d/38001A00400122_3d.jpg) |
| [`38001A01100436`](enp_44_dossiers/38001A01100436.md) | Barranco de Erques | Adeje | 1960 | `2_agriculture` | **114** | 0 / 0.0 | 1 | Los jardines de abamas suites e resort | [3D](enp_44_dossiers/img_3d/38001A01100436_3d.jpg) |
| [`38001A01100014`](enp_44_dossiers/38001A01100014.md) | Barranco de Erques | Adeje | 1985 | `2_agriculture` | **66** | 0 / 0.0 | 1 | Los jardines de abamas suites e resort | [3D](enp_44_dossiers/img_3d/38001A01100014_3d.jpg) |
| [`38001A00400128`](enp_44_dossiers/38001A00400128.md) | Barranco del Infierno | Adeje | 1988 | `2_agriculture` | **636** | 124 / 126.0 | 0 | Vrbo Property | [3D](enp_44_dossiers/img_3d/38001A00400128_3d.jpg) |
| [`38001A01100026`](enp_44_dossiers/38001A01100026.md) | Barranco de Erques | Adeje | 1950 | `2_agriculture` | **384** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100026_3d.jpg) |
| [`38001A00400471`](enp_44_dossiers/38001A00400471.md) | Caldera del Rey | Adeje | 1935 | `2_agriculture` | **178** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400471_3d.jpg) |
| [`38001A01100440`](enp_44_dossiers/38001A01100440.md) | Barranco de Erques | Adeje | 1960 | `2_agriculture` | **171** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100440_3d.jpg) |
| [`38001A01100018`](enp_44_dossiers/38001A01100018.md) | Barranco de Erques | Adeje | 1987 | `2_agriculture` | **111** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100018_3d.jpg) |
| [`38001A01100076`](enp_44_dossiers/38001A01100076.md) | Barranco de Erques | Adeje | 1990 | `2_agriculture` | **95** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100076_3d.jpg) |
| [`38001A01100074`](enp_44_dossiers/38001A01100074.md) | Barranco de Erques | Adeje | 1993 | `2_agriculture` | **65** | 31 / 12.9 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100074_3d.jpg) |
| [`38001A01100043`](enp_44_dossiers/38001A01100043.md) | Barranco de Erques | Adeje | 1998 | `2_agriculture` | **60** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100043_3d.jpg) |
| [`38001A01100051`](enp_44_dossiers/38001A01100051.md) | Barranco de Erques | Adeje | 1985 | `2_agriculture` | **56** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100051_3d.jpg) |
| [`38001A01100053`](enp_44_dossiers/38001A01100053.md) | Barranco de Erques | Adeje | 1960 | `2_agriculture` | **43** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100053_3d.jpg) |
| [`38017A00200083`](enp_44_dossiers/38017A00200083.md) | Montaña Roja | Granadilla de Abona | 2000 | `2_agriculture` | **0** | 0 / 0.0 | 5 | New, Cosy Apartment at La Tejita Beach | [3D](enp_44_dossiers/img_3d/38017A00200083_3d.jpg) |
| [`38001A00400434`](enp_44_dossiers/38001A00400434.md) | Caldera del Rey | Adeje | 1960 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Playa de las Americas heated private pool Costa Adeje south west coast of Tenerife | [3D](enp_44_dossiers/img_3d/38001A00400434_3d.jpg) |
| [`38001A00400461`](enp_44_dossiers/38001A00400461.md) | Caldera del Rey | Adeje | 2011 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Finca La Caldera | [3D](enp_44_dossiers/img_3d/38001A00400461_3d.jpg) |
| [`38001A00400004`](enp_44_dossiers/38001A00400004.md) | Caldera del Rey | Adeje | 1987 | `2_agriculture` | **0** | 0 / 0.0 | 1 | Playa de las Americas heated private pool Costa Adeje south west coast of Tenerife | [3D](enp_44_dossiers/img_3d/38001A00400004_3d.jpg) |
| [`38001A00400462`](enp_44_dossiers/38001A00400462.md) | Caldera del Rey | Adeje | 1960 | `3_industrial` | **0** | 0 / 0.0 | 0 | Finca verduras | [3D](enp_44_dossiers/img_3d/38001A00400462_3d.jpg) |
| [`38001A00400432`](enp_44_dossiers/38001A00400432.md) | Caldera del Rey | Adeje | 1994 | `2_agriculture` | **0** | 0 / 7.3 | 5 | Finca verduras | [3D](enp_44_dossiers/img_3d/38001A00400432_3d.jpg) |
| [`38001A01100040`](enp_44_dossiers/38001A01100040.md) | Barranco de Erques | Adeje | 1987 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Villa Sol Finca Orchilla | [3D](enp_44_dossiers/img_3d/38001A01100040_3d.jpg) |
| [`38001A01100081`](enp_44_dossiers/38001A01100081.md) | Barranco de Erques | Adeje | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Tenplata - Holiday Home | [3D](enp_44_dossiers/img_3d/38001A01100081_3d.jpg) |
| [`38001A01100077`](enp_44_dossiers/38001A01100077.md) | Barranco de Erques | Adeje | 1990 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Tenplata - Holiday Home | [3D](enp_44_dossiers/img_3d/38001A01100077_3d.jpg) |
| [`002000400CS21E`](enp_44_dossiers/002000400CS21E.md) | Barranco de Erques | Adeje | 1981 | `1_residential` | **0** | 0 / 0.0 | 1 | Los jardines de abamas suites e resort | [3D](enp_44_dossiers/img_3d/002000400CS21E_3d.jpg) |
| [`38001A00100109`](enp_44_dossiers/38001A00100109.md) | Barranco de Erques | Adeje | 1985 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Los jardines de abamas suites e resort | [3D](enp_44_dossiers/img_3d/38001A00100109_3d.jpg) |
| [`38001A00400129`](enp_44_dossiers/38001A00400129.md) | Barranco del Infierno | Adeje | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | Vrbo Property | [3D](enp_44_dossiers/img_3d/38001A00400129_3d.jpg) |
| [`001900100CR39G`](enp_44_dossiers/001900100CR39G.md) | Malpaís de La Rasca | Arona | 1950 | `1_residential` | **277** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/001900100CR39G_3d.jpg) |
| [`38001A00400020`](enp_44_dossiers/38001A00400020.md) | Caldera del Rey | Adeje | 1994 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400020_3d.jpg) |
| [`38001A01100050`](enp_44_dossiers/38001A01100050.md) | Barranco de Erques | Adeje | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100050_3d.jpg) |
| [`000500200CS30A`](enp_44_dossiers/000500200CS30A.md) | Montaña de Guaza | Arona | 1982 | `1_residential` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/000500200CS30A_3d.jpg) |
| [`38006A00200016`](enp_44_dossiers/38006A00200016.md) | Montaña de Guaza | Arona | 1990 | `1_residential` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38006A00200016_3d.jpg) |
| [`38001A00400029`](enp_44_dossiers/38001A00400029.md) | Caldera del Rey | Adeje | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400029_3d.jpg) |
| [`38006A00200005`](enp_44_dossiers/38006A00200005.md) | Montaña de Guaza | Arona | 1998 | `1_residential` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38006A00200005_3d.jpg) |
| [`38001A00400464`](enp_44_dossiers/38001A00400464.md) | Caldera del Rey | Adeje | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400464_3d.jpg) |
| [`38001A01100021`](enp_44_dossiers/38001A01100021.md) | Barranco de Erques | Adeje | 1980 | `2_agriculture` | **0** | 0 / 3.5 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A01100021_3d.jpg) |
| [`38001A00400033`](enp_44_dossiers/38001A00400033.md) | Caldera del Rey | Adeje | 1987 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400033_3d.jpg) |
| [`38005A00610375`](enp_44_dossiers/38005A00610375.md) | Montaña Centinela | Arico | 1998 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38005A00610375_3d.jpg) |
| [`38001A00400034`](enp_44_dossiers/38001A00400034.md) | Caldera del Rey | Adeje | - | `-` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400034_3d.jpg) |
| [`38001A00400031`](enp_44_dossiers/38001A00400031.md) | Caldera del Rey | Adeje | 1950 | `2_agriculture` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38001A00400031_3d.jpg) |
| [`38017A00200059`](enp_44_dossiers/38017A00200059.md) | Montaña Roja | Granadilla de Abona | 1980 | `3_industrial` | **0** | 0 / 0.0 | 0 | - | [3D](enp_44_dossiers/img_3d/38017A00200059_3d.jpg) |
