# Anexo II — Lógica del Índice de Riesgo Territorial (`0–100`)

El índice de riesgo (`risk_score`, escala entera `0–100`) implementado en `src/enp_reverse_vacation_audit.py` permite ordenar los expedientes por prioridad inspectora de forma **determinista, auditable y reproducible**, sin cajas negras estadísticas.

## A2.1 Fórmula aditiva y criterios de activación

Para toda entidad turística válida (no descartada como marcador erróneo ni solape urbano), la puntuación es la suma de las alertas activas, acotada en un máximo de `100` puntos:

| Alerta / Factor | Peso | Regla determinista de activación | Fundamento normativo / territorial |
| :--- | ---: | :--- | :--- |
| **Ubicación en ENP (`flag_in_enp_core`)** | **+25** *(o +10)* | `+25` si el inmueble se halla estrictamente dentro del ENP (`dist_enp_m = 0,0 m`); `+10` si se ubica en la franja perimetral de `0–50 m` en Suelo Rústico (`SR*`) | Protección reforzada en Espacios Naturales Protegidos (*Ley 12/1994* y *Ley 4/2017*) |
| **Alojamiento no registrado (`flag_shadow_vv`)** | **+25** | Anuncio activo en Google Maps / portales OTA sin ninguna Vivienda Vacacional inscrita compatible en un radio de `110 m` | Posible explotación turística clandestina sin declaración responsable (*Decreto 113/2015*) |
| **Disfraz agrario (`flag_agri_disguise`)** | **+20** | Edificación clasificada como `2_agriculture` o `Agrario` que alberga uso turístico o unidades `VIVIENDA` en el desglose fiscal (`lcons`) | Discrepancia grave entre uso agrario declarado y explotación residencial/turística |
| **Construcción posterior a 1994 (`flag_post_1994`)** | **+20** | Año de construcción en Catastro `> 1994` (edificio principal o de la misma parcela `<= 25 m`) o ampliación no catastrada Fase 2 `>= 25 m²` | Obra ejecutada tras la declaración de la Red Canaria de EENNPP (*Ley 12/1994*) |
| **Construcción posterior a 2017 (`flag_post_2017`)** | **+5** | Año de construcción `> 2017` | Obra reciente posterior a la *Ley 4/2017* del Suelo de Canarias |
| **Obra inacabada / estado exterior (`CONFIRMED_UNFINISHED`)** | **+15** | Confirmación visual directa (Street View / fotos del anuncio) de fábrica en bloque visto sin enfoscar, anexos precarios o acabados inacabados | Incompatibilidad potencial con habitabilidad (*Decreto 117/2006*) y CEE (*RD 390/2021*) |

*Nota sobre el Registro Oficial de CEE:* La verificación contra `rcee_canarias.csv` (`has_official_cee`, `cee_rating`) se adjunta como columna probatoria independiente junto al índice para distinguir con rigor entre evidencia física y situación documental.

## A2.2 Reglas de depuración y degradación por Control de Calidad Visual

Para evitar que errores de geocodificación o solapes de borde contaminen la lista prioritaria, se aplican dos degradaciones explícitas:

- **`suspected_misplaced_pin` → `risk_score = 15`:** Asignado automáticamente si el marcador carece de edificio catastral en `35 m`, de detecciones Fase 2 en `40 m` y de superficie construida (`0 m²`), o tras confirmación visual de parcela vacía / nave agrícola (*Caldera del Rey*, ladera de *Montaña de Guaza*, camino agrícola de *Erques*).
- **`urban_boundary_overlap` → `risk_score = 10`:** Asignado cuando el inmueble pertenece a un bloque urbano consolidado (`SUC` / `SUSNO`) de Palm-Mar, Los Cristianos o Los Gigantes rozado por la geometría 1:25.000 del límite del ENP.

## A2.3 Ejemplos de cálculo verificados

![Desglose del índice de riesgo en 5 casos tipo](../figures/fig_risk_breakdown.svg)
*Figura A2.1: Composición aditiva de la puntuación de riesgo (0–100) en cinco fincas representativas identificadas por su Referencia Catastral y efecto de las reglas de depuración por control visual.*

| Ref. Catastral y caso | Desglose de puntos | Puntuación final |
| :--- | :--- | ---: |
| **`38006A00200020`** — Casa Martin (Guaza) | Perímetro `SRPA-1` (`+10`) + `SHADOW_VV` (`+25`) + `AGRI_DISGUISE` (`+20`) + `POST_1994` (`+20`, 1995) + `CONFIRMED_UNFINISHED` (`+15`) | **90** |
| **`38001A01100082`** — Tenplata (Erques; VV en `38001A01100096`) | Interior ENP (`+25`) + inscrito (`0`) + `AGRI_DISGUISE` (`+20`) + `POST_1994` (`+20`, 2002/2006) + `CONFIRMED_UNFINISHED` (`+15`) | **80** |
| **`002400200CS31C`** — Jardines de Ifonche (Infierno) | Perímetro `SRPN` (`+10`) + `SHADOW_VV` (`+25`) + residencial 1900 (`0`) + acabado (`0`) | **35** |
| **`38001A00400461`** — Villa del Sol (*Caldera del Rey*, pin erróneo) | Descartado visualmente (invernaderos de platanera) → `suspected_misplaced_pin` | **15** |
| **`2813701CS3021S`** — Edificio Flamingo (*Palm-Mar*, borde Guaza) | Bloque urbano `SUC` → `urban_boundary_overlap` | **10** |
