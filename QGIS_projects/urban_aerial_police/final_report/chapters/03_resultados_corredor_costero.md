# Capítulo 4 — Resultados Consolidados del Corredor Costero

## 4.1 Depuración visual, embudo ENP y separación por Registro Oficial de CEE

El barrido inverso integral de los `18` EENNPP del corredor (`96` círculos) confirmó que **`11` espacios naturales están completamente libres** de alojamientos turísticos. Sobre las `63` entidades halladas en los `7` ENP restantes, el control visual descartó **56 falsos positivos (`88,9 %`)** —`33` bloques urbanos en bordes `SUC/SUSNO` (Palm-Mar, Los Cristianos, Los Gigantes) y `23` pines mal geolocalizados (*Caldera del Rey*, ladera virgen de *Guaza*)—, aislando **7 casos reales ENP/SR** sin ruido (`5` con alerta y `2` conformes).

En paralelo, el **Flujo Directo** dentro de los EENNPP aportó dos vías complementarias: la Fase 0b aisló `5` fincas agrarias con piscina en EENNPP —de las que se documentaron en dosier completo las **3 fincas con mayor superficie de vivienda oculta** (`38001A00400128`, `38001A00400123` y `38001A01100074`, convergiendo `38001A00400128` con el flujo inverso)—, mientras que la Fase 3 (Gemini VLM sobre `44` detecciones sin catastrar en EENNPP) clasificó **`8` viviendas**, `17` almacenes y `19` falsos positivos; su hallazgo principal —la ampliación no catastrada de `358 m²` en Montaña de Guaza (`38006A00200016`)— pasó a la tabla maestra, quedando las otras `7` detecciones (`24–325 m²` en Montaña Roja, Guaza, Erques y Caldera del Rey) registradas en QGIS como cartera secundaria de inspección.

Al cruzar las **11 parcelas verificadas** resultantes (las `8` fincas con alertas frente a `3` parcelas registradas: las `2` fincas conformes `002000400CS21E` y `38001A01100444`, más la parcela vecina `38001A01100096` donde figura inscrita la VV de *Tenplata*) contra los `166.869` CEE de Tenerife, **el 100 % (`8/8`) de las fincas con alertas carecen de CEE**, frente al **100 % (`3/3`)** de las parcelas registradas, que sí poseen certificado vigente (`D`, `E`, `G`).

![Depuración visual 18 EENNPP y separación CEE](../figures/fig_enp_funnel_cee.svg)
*Figura 4.1: Izquierda — depuración visual de 63 entidades brutas en 18 EENNPP hasta 7 casos reales verificados. Derecha — separación perfecta en el Registro Autonómico: 8/8 fincas con alerta sin CEE frente a 3/3 parcelas registradas con CEE vigente (*002000400CS21E, 38001A01100444 y la parcela vecina 38001A01100096 vinculada a Tenplata).*

## 4.2 Distribución municipal en Suelo Rústico (`12` municipios)

De las **`2.535` obras sin catastrar** (`strict_p90`) detectadas en Fase 2 a lo largo de los 12 municipios, `118` se resuelven en el prefiltro determinista (`61` ampliaciones/solapes sobre huellas catastrales y `57` láminas de piscina aisladas), quedando **`2.417` polígonos en cola VLM** cuya distribución municipal se compara a continuación con los **`420` edificios agrarios con piscina en `25 m`**:

![Marcador municipal de obra no catastrada y piscinas en suelo agrario](../figures/fig_municipality_sr_bars.svg)
*Figura 4.2: Distribución por municipio de los 2.417 candidatos Fase 2 en cola VLM (de 2.535 totales, izquierda) y los 420 edificios declarados como agrarios con piscina en 25 m (derecha) en el corredor costero Sur y Oeste.*

<!-- pagebreak -->

## 4.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP

Cada expediente se indexa directamente por su **Referencia Catastral (`REFCAT`)** como identificador único. Los casos destacados enlazan de vuelta a su fotografía en **Hallazgos Destacados** y a su dosier completo en el [portal web](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura). La columna **Riesgo** muestra la puntuación determinista `0–100` del Flujo Inverso (Anexo II):

| Ref. Catastral | Flujo | ENP / Suelo | Inmueble / Caso | Año | Turismo | CEE | Riesgo | Enlaces | Hallazgo clave |
| :--- | :--- | :--- | :--- |---:|:---|:---|---:|:---|:---|
| **`38001A00400128`** | **AMBOS** | Bco. Infierno *(0 m, `SRPN`)* | **Hacienda Lomo Cardón** | 1988 | Sin VV (Vrbo) | **NO** | **90** | [Ficha](#hl-38001A00400128) · [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A00400128_Barranco_del_Infierno.pdf) | Uso agrario con `636 m²` vivienda + piscina `126 m²` |
| **`38006A00200020`** | **INVERSO** | Mta. Guaza *(37,8 m, `SRPA-1`)* | **Casa Martin** | **1995** | Sin VV (Booking) | **NO** | **90** | [Ficha](#hl-38006A00200020) · [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf) | `675 m²`, bloque visto sin revestir y escombros |
| **`38001A01100082`** | **INVERSO** | Bco. Erques *(0 m, `SRPN`)* | **Tenplata / Templata** | **2002** | VV `0003832` *(en `00096`)* | **NO** *(`00096`: G)* | **80** | [Ficha](#hl-38001A01100082) · [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf) | Casa pos-1994 en agrario (`108 m²`) + porche sin catastrar |
| **`38001A00400123`** | **DIRECTO** | Bco. Infierno *(0 m, `SRPN`)* | **Villa Diana** | 1987 | 5 VV en entorno *(150 m)* | **NO** | — | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/02_38001A00400123_Barranco_del_Infierno.pdf) | Uso agrario con `344 m²` vivienda + piscina `46,5 m²` |
| **`38006A00200016`** | **DIRECTO** | Mta. Guaza *(0 m, `SRPN-1`)* | **Ampliación Palm-Mar** | 1990 | Ninguno | **NO** | — | [Ficha](#hl-38006A00200016) · [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/04_38006A00200016_Montana_de_Guaza.pdf) | Núcleo `117 m²` + **ala no catastrada `358 m²`** |
| **`38001A01100074`** | **DIRECTO** | Bco. Erques *(0 m, `SRPN`)* | **Finca con piscina** | 1993 | Ninguno | **NO** | — | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/03_38001A01100074_Barranco_de_Erques.pdf) | Uso agrario con `65 m²` vivienda + piscina `12,9 m²` |
| **`38017A00200083`** | **INVERSO** | Mta. Roja *(0 m, `SRPN`)* | **Camping Mta. Roja** | **2000** | Sin VV (Despegar) | **NO** | **90** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Ocio/hostel. `116 m²` + bungalows y piscina en RNE |
| **`002400200CS31C`** | **INVERSO** | Bco. Infierno *(8,7 m, `SRPN`)* | **Jardines de Ifonche** | 1900 | 0 VV y 0 C. Rural | **NO** | **35** | [Ficha](#hl-002400200CS31C) · [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Habitaciones cueva boutique (`174 m²`, web propia) |
| **`002000400CS21E`** | **INVERSO** | Bco. Erques *(0 m, `SRPN`)* | **G. Inmob. Elodiaz** | 1981 | VV `0095936` | **SÍ (E)** | **25** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Residencial 2 unidades (`328 m²`), pre-1994, 2 CEE |
| **`38001A01100444`** | **INVERSO** | Bco. Erques *(42,6 m, `SRPT-1`)* | **VV `A-38-4-0009267`** | 1999 | VV `0009267` | **SÍ (D)** | **30** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Residencia acabada (`274 m²`) fuera de ENP; CEE vigente |

<div class="card-grid">
  <div class="case-card">
    <div class="card-head risk-med">38001A00400123 · Villa Diana — Barranco del Infierno</div>
    <img src="../../coastal_corridor/enp_44_reportajes/img/38001A00400123_streetview.jpg" alt="Villa Diana Street View">
    <div class="card-body">Muro opaco y barrera de acceso (Street View mayo 2026) ocultando vivienda de <code>344 m²</code> y piscina de <code>46,5 m²</code> bajo etiqueta agraria.</div>
  </div>
  <div class="case-card">
    <div class="card-head risk-teal">38001A01100074 · Finca con piscina — Barranco de Erques</div>
    <img src="../../coastal_corridor/enp_44_reportajes/img/38001A01100074_vista_3d.jpg" alt="38001A01100074 3D">
    <div class="card-body">Tres volúmenes residenciales y piscina (1993) enclavados entre invernaderos de platanera dentro del Paisaje Protegido (<code>0</code> CEE oficiales).</div>
  </div>
</div>
