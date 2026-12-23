# Capítulo 2b — Piloto Diagnóstico en El Fraile (Arona): Hallazgos, Trampas Legales y Validación IA

Antes de escalar la auditoría a los 12 municipios costeros, el piloto de **El Fraile (Arona)** permitió descubrir anomalías territoriales, jurídicas y catastrales clave que estructuran el sistema completo.

## 2b.1 Trampas jurídicas y paradojas catastrales verificadas

- **Reviviscencia del PGO de Arona de 1994:** La sentencia del **TSJC de 25 de abril de 2014** anuló íntegramente el PGO de 2011, devolviendo vigencia al **PGO de 1994**. En la capa homogeneizada SIPU 2.1, `SRPA-1` traduce el antiguo `SNU 16a` (*Interés Agrícola*). En las bandas de protección de infraestructuras (`SRPI`, `187` edificios con solape en Arona), la cartografía real sobre ortofoto prevalece sobre esquinas CAD esquemáticas de 1994 (óvalo B).
- **Paradoja Catastro frente a Registro de la Propiedad:** Aunque las viviendas sin licencia en Suelo Rústico no pueden inscribirse en el Registro de la Propiedad, el Catastro fiscal sí las cartografía y tributa: en Arona afloran **`3.065` edificios en `SR*`**, de los cuales **`2.452` (`80,0 %`)** constan ya como residenciales (`296` en el entorno inmediato de El Fraile). No obstante, el Catastro es una foto fija fiscal que también contiene etiquetas obsoletas (p. ej., `38006A00400277`, rotulada como residencial pese a presentar aspecto de nave y acopios).
- **Parcelaciones informales en fincas indivisas (Estrella del Sur):** Fincas rústicas de gran tamaño sin segregación legal (`38006A00400359` de `8.830 m²`, `00384` de `4.846 m²`, `00356` de `12.625 m²`, `00358` de `16.146 m²`) albergan calles privadas pavimentadas, chalets y piscinas, detectables de forma determinista por anomalía de cardinalidad (`área > 3.000 m²` y `>= 2` viviendas).
- **Piscinas («albercas») codificadas como edificios (`002200800CS30B`):** En *C/ Trujillo 2* (1997), una piscina con forma orgánica/riñón de `20,3 m²` figura fusionada dentro del edificio residencial en Catastro INSPIRE (`DEPORTIVO 19 m²`, `numberOfFloorsAboveGround = 0`). En Canarias persiste la picaresca histórica de declarar piscinas recreativas como *albercas* agrícolas (e incluso trampolines como «torres de observación de calidad del agua»).

## 2b.2 Parque informal de caravanas/bungalows y validación VLM (`191` tarjetas)

El mayor foco sin catastrar de El Fraile —el **parque informal de caravanas y bungalows en `38006A00400280`** (`16.464 m²`, al noroeste)— había sido descartado inicialmente por un filtro de manchas `> 5.000 m²`. Al segmentarlo mediante máximos locales `5×5`, se recuperaron **`32` viviendas no catastradas (`4.150,1 m²`)**.

| Métrica de validación en El Fraile (`191` detecciones `strict_p90`) | `vivienda` | `almacen_o_cobertizo` | `no_edificacion_fp` |
| :--- | ---: | ---: | ---: |
| Polígonos clasificados por Gemini v3 (`74,3 s`, 0 fallos) | **67** (`13.519 m²`) | **61** (`6.844 m²`) | **63** (`33,0 %` FP filtrados) |
| Presencia de piscina/jacuzzi `>= 2,5 m²` en `25 m` (**separación `4,5×`**) | **40 (`59,7 %`)** | **8 (`13,1 %`)** | `17` *(incl. 5 piscinas HSV)* |

En la comparativa sobre `N = 70` tarjetas duales (`896×448 px`, 6-shot), **`Gemini 3.5 Flash-Lite`** fue ~`15×` más rápido que **`Qwen2.5-VL-7B`** local en RTX 5070 (`74,3 s` frente a `~16 s/tarjeta`) y alcanzó **`10/10`** en el conjunto visual de control (`60,0 %` acuerdo 3 clases / `81,4 %` binario con el modelo local).

<div class="fraile-trio"></div>
