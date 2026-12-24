# Editorial & Technical Critique — `Informe_Final_Policia_Aerea_del_Suelo.pdf`

**Reviewed file:** `final_report/Informe_Final_Policia_Aerea_del_Suelo.pdf` (21 pages, built 2026-12-23)

---

## Overall Assessment

**Strong foundation.** The "Hallazgos Destacados" visual gallery upfront (pp. 2–3), the dual-flow framing (Direct + Reverse), the official RCEE cross-check (`8/8` vs `3/3`), and the clean XeLaTeX visual hierarchy make this read much closer to a real institutional audit than a typical university assignment.

However, a page-by-page inspection reveals **concrete layout defects**, **reconcilable number/narrative gaps**, and **missing core coverage** (especially a corridor map and a proper Methodology + Limitations section) that should be fixed before submission.

---

## 1. Presentation & Layout Issues (Page-by-Page)

| Page(s) | Severity | Issue | Fix |
| :--- | :--- | :--- | :--- |
| **p. 1** | Medium | Cover lacks author name, university/degree, subject, and supervisor; GitHub URL is visually truncated with `...`. | Add author/course metadata block; display short clean label or full link cleanly. |
| **p. 4 → p. 5** | High | Caption of `Figura 1.1` splits mid-sentence across the page break (`...64-D a 10` on p. 4, `m en Google Earth Engine.` on p. 5). | Wrap figure + caption in a `figure` float (`[H]` or `[htbp]`) or `minipage`, and slightly reduce image height (~5–8%). |
| **p. 5 & p. 6** | Low | Both pages are ~45% empty because of forced spacing around the table and Fig. 1.2. | Allow natural float placement once Fig. 1.1 is tightened. |
| **p. 6 & p. 8** | Medium | `Figura 1.2` shows colored zoning layers (`SRPA-1`, `SRPI`, etc.) with **no color legend**, and p. 8 references `(óvalo B)` without citing `Figura 1.2 (pág. 6)`. | Add compact color legend to Fig. 1.2 and add explicit cross-reference `(ver Figura 1.2, óvalo B)`. |
| **p. 7** | Low | `Figura 2.1` uses ASCII `->` arrows (`Territorio -> Anomalías`, `63 -> 7`), English `402k`, and mentions `(generada con Graphviz)` in the caption. | Replace `->` with `→`, `402k` with `402.363`, and drop `(generada con Graphviz)` from the formal caption. |
| **p. 9** | High | **Orphan figure page:** `Figura 2b.1` (ID 93) sits alone with ~60% blank space below it. | Reduce vertical footprint slightly or let text flow around it (or place alongside a 2nd El Fraile validation card so p. 9 feels intentional). |
| **p. 10** | Medium | `Figura 3.2` Y-axis labels miss Spanish tildes (`Guimar`, `Guia de Isora`). `Figura 3.1` uses English decimal dots (`11.1%`, `36.5%`, `52.4%`) while prose uses Spanish commas (`88,9 %`). | Fix accents (`Güímar`, `Guía de Isora`) and standardize decimal comma formatting across all Matplotlib figures. |
| **p. 11** | Medium | `Tabla Maestra` (11 columns) is very cramped: `m)` and `m²` orphan onto new lines, narrow text wraps to 5–6 lines. | Merge `ENP` + `Suelo` or `Ficha` + `PDF`, or render Table 3.3 on a rotated landscape page for clean breathing room. |
| **p. 12** | High | `Figura 4.1` title drops the en-dash: `(1994 2026)` instead of `(1994–2026)`. | Fix font glyph / use ASCII `-` or ensure DejaVu/Liberation/TeX font renders `–` cleanly in Matplotlib PDF export. |
| **p. 12 → p. 13** | **Critical** | **Single-line widow page!** Page 13 contains literally **one line of text** (`como puerta trasera para la terciarización turística...`) on an otherwise blank page before Annex I. | Tighten spacing slightly on p. 12 (e.g., Fig. 4.1 height `-5 mm` or `\enlargethispage{1\baselineskip}`) so Section 4.3 finishes cleanly on p. 12. |
| **p. 14 → p. 15** | High | `Figura A1.1` chart is at the bottom of p. 14, while its **caption** is orphaned at the top of p. 15! | Wrap chart + caption in a non-splittable `minipage`/float and reduce Fig. A1.1 height slightly. |
| **p. 15** | High | The 12-column Annex I table crushes column 1 (`Tipología`): `Hotel Urbano / Emblem. / ...` wraps to 10 lines with broken words (`Ur-bano`, `Em-blem.`, `Turís-tica`, `Tene-rife`) and `Apartamento` nearly collides with `0`. | Use `\footnotesize`, widen column 1, abbreviate `Hotel Urbano / Emblem. / Villa` cleanly (e.g. `Otros (H. Urb./Embl./Villa)`), and increase inter-column gap slightly. |
| **p. 16 → p. 17** | Low | Section `A2.2` starts at the very bottom of p. 16 with 1.5 lines of bullet 1, splitting mid-sentence onto p. 17. | Keep heading + first bullet together (`\needspace{4\baselineskip}`). |
| **p. 17** | Medium | `Figura A2.1` x-axis drops the en-dash: `(0 100)` instead of `(0–100)`. | Same Matplotlib dash fix as Fig. 4.1. |
| **p. 21** | **Critical** | `Conclusiones Personales` is still the unfilled pink placeholder template, and sits *after* all 4 Annexes. | Write the personal conclusions and move them **before Annex I** (as Chapter 5 / Section 4.4). |

---

## 2. Cohesiveness & Internal Consistency

1. **`8/8` + `3/3` = 11, vs. "10 Casos Verificados" (pp. 1, 7, 10, 11):**
   - Section 3.1 and Fig. 3.1B state `8/8 sin CEE` vs `3/3 con CEE (D, E, G)`, which sums to **11** parcels, while Table 3.3 lists **10** cases (8 with `NO`, 2 with `SÍ (E)` and `SÍ (D)`).
   - The 3rd CEE parcel (`G`) is the neighboring parcel `38001A01100096` linked to Case 3 (`Tenplata`). This is valid, **but never explicitly explained in Section 3.1 or Fig. 3.1B**, creating an immediate apparent arithmetic error. Add a one-line clarification.
2. **`2.535` vs. `2.417` unmapped works (pp. 1, 7, 10, 12):**
   - Cover, Fig. 2.1, and Ch. 4 cite **`2.535` obras sin catastrar**, whereas Fig. 3.2A plots **`2.417` candidatos Fase 2 (pend. VLM)** — an unexplained gap of `118` polygons. Add a brief note reconciling total `strict_p90` detections (`2.535`) vs. non-audited pending backlog (`2.417`).
3. **`15 capas municipales SIPU` vs. `12 municipios` (p. 15):**
   - Annex I mentions `15 capas municipales SIPU CLA.shp` right next to `fuera de los 12 municipios del corredor costero`. Clarify why 15 SIPU layers were loaded (e.g., 12 coastal + 3 adjacent/control municipalities).
4. **Dropped alert cases between Chapter 3 and Chapter 4:**
   - Table 3.3 lists **8 alert cases**, including **Case 7 (`Camping Mta. Roja`, built 2000, inside RNE `0 m`, no VV, no CEE)** and **Case 6 (`Finca con piscina`, `38001A01100074`)**.
   - Yet Section 4.2 (*Recomendaciones operativas*) completely omits **Case 7** (even though it is a post-1994 commercial hospitality site inside a Special Nature Reserve!) and **Case 6**. Account for all 8 alert cases in the priority tiers.
5. **Possible proximity-artifact contradiction in Row 4 (`Villa Diana`, p. 11):**
   - Row 4 lists `Turismo: Anuncio y 5 VV`, yet the project's own reversed workflow explicitly warns that radius matching sweeps in neighboring VVs in clustered ravines. Verify whether those `5 VV` belong to parcel `38001A00400123` itself or were a `150 m` forward-pipeline artifact.
6. **Disconnected `risk_score` (Annex II vs. Table 3.3):**
   - Annex II carefully defines the `0–100` risk index, yet **Table 3.3 never displays the risk score** of the 10 cases. Adding a `Riesgo` column (or grouping Table 3.3 by risk score) would unify Chapter 3 and Annex II.
7. **Patched chapter numbering (`Capítulo 2b`) & uneven technical register:**
   - Renumber chapters sequentially (`Cap. 1` Intro, `Cap. 2` Metodología, `Cap. 3` Piloto El Fraile, `Cap. 4` Resultados Corredor, `Cap. 5` Conclusiones).
   - Replace raw code tokens in executive/showcase sections (pp. 2–3, p. 11: `2_agriculture`, `floors = 0`) with plain Spanish (`uso agrario`, `0 plantas sobre rasante`), keeping exact schema names in Annexes II–IV.

---

## 3. Coverage & Academic Depth Gaps

1. **Missing study-area overview map (BIGGEST content omission):**
   - There is no map showing the **12 coastal municipalities**, the **2.5 km inland band**, the **18 EENNPP boundaries**, and the locations of the **10 verified cases**. Adding one clean QGIS cartographic plate in Section 1.3 or 3.1 would immediately anchor the entire report geographically.
2. **Thin Methodology (Chapter 2 is only ~12 lines of prose + 1 diagram):**
   - Expand Chapter 2 by ~0.5–1 page to explain:
     - How `DINOv2` + `SAM 2.1` thresholds (`strict_p90` vs `balanced_p80`) work and how the `25 m²` habitability prior is applied.
     - How the HSV pool detector distinguishes pools from blue tarps/shade nets (and note its unverified false-positive rate across the `420` suspects).
     - How the `96` deduplicated `200 m` search circles were placed (and rationale for `110 m` VV matching radius).
3. **Unexplained funnel from `44 ENP detections -> 8 VLM viviendas -> 4 Direct cases in Table 3.3`:**
   - Fig. 2.1 reports `8 viviendas` from Stage 3 VLM in ENPs, yet Table 3.3 includes 4 Direct-flow cases (`#1, #4, #5, #6`). Briefly state what the other 4 VLM ENP viviendas were (e.g., consolidated pre-1994 legal dwellings, duplicates, or lower priority) so the funnel closes cleanly.
4. **Missing "Limitations & Threats to Validity" subsection:**
   - Adding a short, candid `4.4 Limitaciones del estudio` (Catastro temporal lag, OTA listings absent from Google Maps Places such as Airbnb-only rentals, `2.417` Stage 2 polygons still pending VLM verification, `420` agri-pool suspects not individually verified on-site, and non-binding nature of aerial evidence pending municipal licensing files) will make the work much stronger before an academic tribunal.
5. **Consistent evidence for Case 7:**
   - Unlike the other highlight cases, `Camping Mta. Roja` (`38017A00200083`) has no visual card or individual dossier. Even a small thumbnail or one-sentence note explaining why it is covered only in the corridor summary would keep coverage symmetrical.

---

## Priority Fix Checklist (Highest Impact First)

1. **Fix critical layout breaks:** eliminate the 1-line orphan on **p. 13**, keep captions attached to **Fig. 1.1 (p. 4)** and **Fig. A1.1 (p. 14)**, fix the crushed **p. 15 table**, and resolve the lone **p. 9** figure.
2. **Complete & relocate `Conclusiones Personales` (p. 21):** write the reflection and place it before Annex I; add author/course metadata to the cover (p. 1).
3. **Reconcile all headline numbers:** explain `8 + 3 = 11` vs `10` cases, `2.535` vs `2.417`, `15` vs `12` SIPU layers, `8 VLM ENP` vs `4 Direct cases`, and verify `5 VV` on Villa Diana.
4. **Fix chart glitches:** missing en-dashes in **Fig. 4.1** & **Fig. A2.1**, missing tildes (`Güímar`, `Guía de Isora`) in **Fig. 3.2**, English decimal dots in **Fig. 3.1**, and missing legend on **Fig. 1.2**.
5. **Fill the 3 coverage gaps:** add a **12-municipality + 18-ENP overview map**, expand **Chapter 2** slightly + add **Limitations**, include **Case 7 (Camping Mta. Roja)** in Section 4.2 recommendations, and renumber `Capítulo 2b` cleanly.

---

## Next-Run Convention (User Rule — 2026-12-23)

- **Prefer `REFCAT` as the primary case identifier:** Never invent arbitrary sequential case IDs (`#1`, `Case 1`, `Ficha 1`, etc.) unless no Cadastral Reference (`REFCAT`) exists for the parcel/feature. Use the `REFCAT` directly across tables, cards, map callouts, filenames, and cross-references (also saved permanently in both `urban-aerial-police` and `urban-aerial-police-reverse-vv` skills).
