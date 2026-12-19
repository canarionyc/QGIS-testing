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
