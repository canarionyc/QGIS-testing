<div class="cover">
  <div class="kicker">Trabajo de Fin de Asignatura · Urbanismo y Análisis Territorial · Tenerife</div>
  <h1>Policía Aérea del Suelo</h1>
  <div class="subtitle">Auditoría territorial asistida de edificaciones y alojamientos turísticos en Suelo Rústico y Espacios Naturales Protegidos del Corredor Costero Sur y Oeste de Tenerife</div>
  <div class="meta">
    <strong>Ámbito territorial:</strong> 12 municipios costeros (El Rosario a Santiago del Teide; 263,4 km², 208,3 km² de Suelo Rústico) y 18 Espacios Naturales Protegidos (EENNPP).<br/>
    <strong>Enfoque metodológico:</strong> Doble flujo complementario — Directo (ortofoto + Catastro + IA) e Inverso (Registro Turístico + mercado online → Planeamiento + Catastro + Registro Oficial de CEE).<br/>
    <strong>Repositorio web y expedientes completos:</strong> <a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura">https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura</a><br/>
    <strong>Fecha de edición:</strong> 23 de diciembre de 2026.
  </div>
</div>

<div class="cover-strip">
  <img src="../coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg" alt="Casa Martin">
  <img src="../coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg" alt="Hacienda Lomo Cardón 3D">
  <img src="../coastal_corridor/enp_vv_reportajes/img/38001A01100082_anuncio_ext.jpg" alt="Tenplata">
</div>

## Índice General

0. **Hallazgos Destacados:** Galería visual de los 5 casos de mayor riesgo verificados.
1. **Capítulo 1 — Introducción:** Expansión urbana (2017–2025) y desbordamiento hacia el Suelo Rústico y los EENNPP.
2. **Capítulo 2 — Metodología de Doble Flujo:** Diagrama de arquitectura (Directo + Inverso + Registro Oficial CEE).
3. **Capítulo 3 — Resultados Consolidados:** Indicadores regionales, depuración visual y tabla maestra de 10 casos ENP.
4. **Capítulo 4 — Conclusiones Operativas y Recomendaciones de Inspección.**
5. **Anexo I — Clasificación de Alojamientos Turísticos y Estadísticas por Clase de Suelo (`SRXX`).**
6. **Anexo II — Lógica del Índice de Riesgo Territorial (`0–100`).**
7. **Anexo III — Glosario de Siglas y Términos Técnicos.**
8. **Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico.**
9. **Conclusiones Personales** *(página final reservada para el autor)*.

<!-- pagebreak -->
# Hallazgos Destacados — Casos de Máximo Riesgo Verificados

Antes de entrar en el detalle metodológico, esta galería resume los **cinco casos más representativos** descubiertos en el corredor costero Sur y Oeste de Tenerife. Todos han sido verificados visualmente (ortofoto `12,5 cm`, vista 3D y pie de calle) y cotejados contra el Registro Oficial de CEE de Canarias (**0 certificados inscritos** en los cinco casos).

<div class="card-grid">
  <div class="case-card">
    <div class="card-head risk-high">1 · Casa Martin — Montaña de Guaza (Riesgo 90)</div>
    <img src="../../coastal_corridor/enp_vv_reportajes/img/38006A00200020_calle_sv.jpg" alt="Casa Martin Street View mayo 2026">
    <div class="card-body">
      <strong>Flujo Inverso · Ref. <code>38006A00200020</code> (Arona, <code>SRPA-1</code>, 1995)</strong><br/>
      Conjunto de <code>675 m²</code> a <code>37,8 m</code> del Monumento Natural. Anunciado en Booking.com con <strong>0 registros VV</strong> y <strong>0 CEE oficiales</strong>. Vista de mayo 2026 muestra bloque de hormigón visto sin revestir, pintura desconchada y escombros.
      <br/><a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf">Descargar dosier PDF en portal web</a>
    </div>
  </div>
  <div class="case-card">
    <div class="card-head risk-high">2 · Hacienda Lomo Cardón — Barranco del Infierno (Riesgo 90)</div>
    <img src="../../coastal_corridor/enp_44_reportajes/img/38001A00400128_vista_3d.jpg" alt="Hacienda Lomo Cardón 3D">
    <div class="card-body">
      <strong>Convergencia AMBOS Flujos · Ref. <code>38001A00400128</code> (Adeje, <code>SRPN</code>, 1988)</strong><br/>
      Declarada en Catastro como <code>2_agriculture</code> pero oculta <strong><code>636 m²</code> de vivienda</strong> (incluyendo semisótano de <code>184 m²</code>) + piscina de <strong><code>126 m²</code></strong>. Anuncio activo en Vrbo a <code>55 m</code>, <strong>0 VV</strong> y <strong>0 CEE</strong>.
      <br/><a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A00400128_Barranco_del_Infierno.pdf">Descargar dosier PDF en portal web</a>
    </div>
  </div>
</div>

<div class="card-grid">
  <div class="case-card">
    <div class="card-head risk-med">3 · Tenplata / Templata — Barranco de Erques (Riesgo 80)</div>
    <img src="../../coastal_corridor/enp_vv_reportajes/img/38001A01100082_cotejo_fachada.jpg" alt="Cotejo visual Tenplata Parcela 82">
    <div class="card-body">
      <strong>Flujo Inverso · Ref. verificada <code>38001A01100082</code> (Adeje, <code>SRPN</code>, 2002)</strong><br/>
      Cotejo fotográfico directo demuestra que la casa alquilada es de <strong>2002 (pos-Ley 12/1994)</strong> en suelo agrario (<code>108 m²</code> vivienda + porche metálico sin catastrar) con <strong>0 CEE</strong>, mientras la inscripción VV y el CEE <code>G</code> figuran en la parcela vecina (<code>00096</code>, 1989).
      <br/><a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf">Descargar dosier PDF en portal web</a>
    </div>
  </div>
  <div class="case-card">
    <div class="card-head risk-teal">4 · Ampliación Guaza (358 m²) &amp; 5 · Cueva Jardines de Ifonche</div>
    <div class="mini-pair">
      <img src="../../coastal_corridor/enp_44_reportajes/img/38006A00200016_vista_3d.jpg" alt="Ampliación Montaña de Guaza 3D">
      <img src="../../coastal_corridor/enp_vv_audit/media/barranco_del_infierno/barranco_del_infierno_01_jardines_de_ifonche_place_0.jpg" alt="Jardines de Ifonche habitación cueva">
    </div>
    <div class="card-body">
      <strong>Izq. (Flujo Directo, <code>38006A00200016</code>):</strong> Ala de teja de <strong><code>358 m²</code> sin catastrar</strong> adosada a vivienda de 1990 en Montaña de Guaza (<strong>0 CEE</strong>).
      <strong>Der. (Flujo Inverso, <code>002400200CS31C</code>):</strong> Habitaciones cueva boutique en Ifonche (<code>8,7 m</code> del Barranco del Infierno, <strong>0 VV</strong>, <strong>0 Casa Rural</strong>, <strong>0 CEE</strong>).
      <br/><a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/04_38006A00200016_Montana_de_Guaza.pdf">Dosier Guaza PDF en portal web</a>
    </div>
  </div>
</div>

<!-- pagebreak -->
# Capítulo 1 — Introducción: Expansión Urbana y Presión sobre el Suelo Rústico y los EENNPP

## 1.1 El desbordamiento territorial en Tenerife (2017–2025)

En una isla de relieve abrupto y superficie estrictamente finita (`2.024,6 km²`), donde casi la mitad del territorio goza de alguna figura de protección ambiental, el crecimiento sostenido de la población residente y de la demanda turística no se absorbe únicamente mediante la densificación de los núcleos urbanos consolidados (`SUC`). Cuando el suelo urbano y urbanizable disponible se satura o se encarece por la presión del mercado turístico, la demanda residencial y de alojamiento tiende a **desbordarse hacia el Suelo Rústico (`SR*`)** —históricamente agrario o de protección territorial— y, en última instancia, hacia los bordes e incluso el interior de los **Espacios Naturales Protegidos (`EENNPP`)**.

Para cuantificar esta dinámica a escala insular antes de descender al detalle parcelario, se ejecutó un análisis multitemporal en **Google Earth Engine (GEE)** empleando representaciones vectoriales satelitales de 64 dimensiones a `10 m` de resolución (`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`, calibradas con *ESA WorldCover v200* y excluyendo cicatrices del incendio de 2023) entre **2017 y 2025**:

| Indicador insular (Tenerife, 2017–2025) | Valor medido |
| :--- | ---: |
| Superficie terrestre analizada | **2.024,6 km²** |
| Superficie edificada / urbana base (2017) | **285,2 km²** |
| Nueva expansión rural → urbana de alta confianza (2017–2025) | **+245,0 ha (+2,45 km², +0,9 %)** |
| Concentración en focos del Corredor Sur (A + B + C + Costa del Silencio) | **97,3 ha (~40 % del crecimiento insular)** |

```{=latex}
\begin{center}
\includegraphics[height=14.2cm,keepaspectratio]{C:/dev/QGIS-testing/gee_tenerife/tenerife_urban_expansion_2017_2025.png}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 1.1: Expansión edificada de alta confianza en Tenerife entre 2017 y 2025 (+245 ha) mediante embeddings satelitales 64-D a 10 m en Google Earth Engine.}
\end{center}
```
Los principales focos de transformación rural → urbana detectados por satélite se concentran precisamente en el **Sur de Tenerife**, donde coinciden el crecimiento demográfico, los ejes viarios y la franja turística:

| Rango | Foco territorial (Coordenadas centroide) | Expansión 2017–2025 |
|---:|:---|---:|
| **1** | **San Isidro / Granadilla de Abona** (`28,0634, -16,5458`) | **+41,2 ha** |
| **2** | **Arona / Las Chafiras — Guargacho** (`28,0473, -16,6620`) | **+20,6 ha** |
| **3** | **Puerto de Granadilla / Polígono Industrial** (`28,1232, -16,4863`) | **+18,7 ha** |
| **4** | **La Laguna / Área Metropolitana** (`28,4768, -16,3396`) | **+16,8 ha** |
| **5** | **Las Galletas / Costa del Silencio — El Fraile** (`28,0174, -16,6868`) | **+16,8 ha** |
| **6** | **Noroeste / Icod — Garachico** (`28,3124, -16,8321`) | **+13,1 ha** |

<!-- pagebreak -->

## 1.2 Del fenómeno macro al problema de disciplina urbanística

El crecimiento difuso sobre el suelo rústico adopta tres formas difíciles de vigilar con inspecciones tradicionales sobre el terreno:

1. **Edificaciones y ampliaciones no cartografiadas:** construcciones nuevas o alas adosadas sin huella en Catastro.
2. **Viviendas encubiertas bajo uso agrario (`2_agriculture`):** fincas declaradas como almacenes que ocultan chalets y piscinas.
3. **Explotación turística sin control en suelos protegidos:** viviendas alquiladas online en `EENNPP` sin registro VV ni CEE.

```{=latex}
\begin{center}
\includegraphics[width=0.92\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/PoC_Arona_ElFraile_Catastro_SR.png}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 1.2: Piloto diagnóstico en El Fraile (Arona) mostrando edificaciones consolidadas sobre \texttt{SRPA-1} (A), invasión de banda viaria \texttt{SRPI} (B) y núcleos sin cartografiar en Catastro (C).}
\end{center}
```
## 1.3 Ámbito del proyecto

El estudio cubre **12 municipios costeros** (El Rosario a Santiago del Teide; `263,4 km²`, `208,3 km²` de Suelo Rústico) y el **100 % de los 18 Espacios Naturales Protegidos** del corredor. Todo el material y los dosieres individuales se publican en [structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura).

<!-- pagebreak -->
# Capítulo 2 — Metodología de Doble Flujo (Directo e Inverso)

La experiencia del piloto de **El Fraile (Arona)** demostró que el barrido aéreo clásico no detecta viviendas ya catastradas sin piscina, mientras que el rastreo turístico no detecta villas privadas no alquiladas. Por ello, el sistema fusiona **dos flujos complementarios** sobre `EPSG:4083` (`REGCAN95 / UTM 28N`), integrados en **PostGIS** y **QGIS**.

```{=latex}
\begin{center}
\includegraphics[width=0.95\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_workflow_dual.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 2.1: Arquitectura completa de doble flujo (generada con Graphviz) integrando detección aérea (DINOv2 + SAM 2.1 + HSV + VLM), auditoría turística inversa (VV + no-VV + Google Maps Places), cruce oficial CEE (402.363 registros) y control de calidad visual.}
\end{center}
```
## 2.1 Claves operativas de cada rama

- **Rama Directa (Fases 0, 0b, 2 y 3):** Cruza planeamiento municipal (`CLA.shp`, PGO Arona 1994 tras la sentencia TSJC de 2014) con Catastro INSPIRE, escanea piscinas azules en espacio **HSV** alrededor de fincas agrarias (`25 m`), segmenta obra sin catastrar con **DINOv2 + SAM 2.1** sobre ortofoto GRAFCAN (`12,5 cm/px`) y audita las `44` detecciones ENP con **Gemini VLM** (tarjetas duales `896×448 px`, umbral habitabilidad `25 m²`, *Decreto 117/2006*).
- **Rama Inversa (Turismo → Territorio y CEE):** Cubre el **100 %** de cada uno de los `18` EENNPP costeros más franja de `50 m` en `SR*` mediante `96` círculos deduplicados (`200 m`), fusiona `30.416` VV + `662` alojamientos no-VV + *Google Maps Places API (New)*, consulta Catastro OVC (`Consulta_DNPRC` + división horizontal `lrcdnp`), verifica el **Registro Oficial de CEE de Canarias** (`rcee_canarias.csv`) y exige **control visual directo** (Street View y ortofoto) para eliminar falsos positivos.

<!-- pagebreak -->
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

<!-- pagebreak -->
# Capítulo 3 — Resultados Consolidados del Corredor Costero

## 3.1 Depuración visual y separación por Registro Oficial de CEE

El barrido integral de los `18` EENNPP del corredor (`96` círculos) confirmó que **`11` espacios naturales están completamente libres** de alojamientos turísticos. Sobre las `63` entidades halladas en los `7` ENP restantes, el control visual descartó **56 falsos positivos (`88,9 %`)** —`33` bloques urbanos en bordes `SUC/SUSNO` (Palm-Mar, Los Cristianos, Los Gigantes) y `23` pines mal geolocalizados (*Caldera del Rey*, ladera virgen de *Guaza*)—, aislando **7 casos reales ENP/SR** sin ruido. Al cruzar todos los casos confirmados (Directo + Inverso) contra los `166.869` CEE de Tenerife, **el 100 % (`8/8`) de los casos con alertas carecen de CEE**, frente al **100 % (`3/3`)** de las parcelas conformes, que sí lo poseen (`D`, `E`, `G`).

```{=latex}
\begin{center}
\includegraphics[width=0.95\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_enp_funnel_cee.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 3.1: Izquierda — depuración visual de 63 entidades brutas en 18 EENNPP hasta 7 casos reales verificados. Derecha — separación perfecta (8/8 sin CEE frente a 3/3 con CEE vigente) en el Registro Autonómico.}
\end{center}
```
## 3.2 Distribución municipal en Suelo Rústico (`12` municipios)

```{=latex}
\begin{center}
\includegraphics[width=0.95\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_municipality_sr_bars.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 3.2: Distribución por municipio de los 2.417 candidatos Fase 2 sin catastrar (izquierda) y los 420 edificios declarados como agrarios con piscina en 25 m (derecha) en el corredor costero Sur y Oeste.}
\end{center}
```
<!-- pagebreak -->

## 3.3 Tabla Maestra Unificada de los 10 Casos Verificados en EENNPP

Todos los dosieres individuales están publicados en el portal web del proyecto ([casos PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura)):

| # | Flujo | ENP | Inmueble / Caso | Suelo | Ref. Catastral | Año | Turismo | CEE | Dosier | Hallazgo clave |
|---:|:---|:---|:---|:---|:---|---:|:---|:---|:---|:---|
| **1** | **AMBOS** | Bco. Infierno *(0 m)* | **Hacienda Lomo Cardón** | `SRPN` | `38001A00400128` | 1988 | Sin VV (Vrbo) | **NO** | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A00400128_Barranco_del_Infierno.pdf) | `2_agriculture` con `636 m²` vivienda + piscina `126 m²` |
| **2** | **INVERSO** | Mta. Guaza *(37,8 m)* | **Casa Martin** | `SRPA-1` | `38006A00200020` | **1995** | Sin VV (Booking) | **NO** | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/02_38006A00200020_Casa_Martin_Montana_de_Guaza.pdf) | `675 m²`, bloque visto sin revestir y escombros |
| **3** | **INVERSO** | Bco. Erques *(0 m)* | **Tenplata / Templata** | `SRPN` | `38001A01100082` | **2002** | VV `0003832` (P.96) | **NO** *(P.96: G)* | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/01_38001A01100082_Tenplata_Barranco_de_Erques.pdf) | Casa pos-1994 en agrario (`108 m²`) + porche sin catastrar |
| **4** | **DIRECTO** | Bco. Infierno *(0 m)* | **Villa Diana** | `SRPN` | `38001A00400123` | 1987 | Anuncio y 5 VV | **NO** | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/02_38001A00400123_Barranco_del_Infierno.pdf) | `2_agriculture` con `344 m²` vivienda + piscina `46,5 m²` |
| **5** | **DIRECTO** | Mta. Guaza *(0 m)* | **Ampliación Palm-Mar** | `SRPN-1` | `38006A00200016` | 1990 | Ninguno | **NO** | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/04_38006A00200016_Montana_de_Guaza.pdf) | Núcleo `117 m²` + **ala no catastrada `358 m²`** |
| **6** | **DIRECTO** | Bco. Erques *(0 m)* | **Finca con piscina** | `SRPN` | `38001A01100074` | 1993 | Ninguno | **NO** | [PDF](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/03_38001A01100074_Barranco_de_Erques.pdf) | `2_agriculture` con `65 m²` vivienda + piscina `12,9 m²` |
| **7** | **INVERSO** | Mta. Roja *(0 m)* | **Camping Mta. Roja** | `SRPN` | `38017A00200083` | **2000** | Sin VV (Despegar) | **NO** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | `OCIO HOSTEL. 116 m²` + bungalows y piscina en RNE |
| **8** | **INVERSO** | Bco. Infierno *(8,7 m)* | **Jardines de Ifonche** | `SRPN` | `002400200CS31C` | 1900 | 0 VV y 0 C. Rural | **NO** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Habitaciones cueva boutique (`174 m²`, web propia) |
| **9** | **INVERSO** | Bco. Erques *(0 m)* | **G. Inmob. Elodiaz** | `SRPN` | `002000400CS21E` | 1981 | VV `0095936` | **SÍ (E)** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Residencial 2 unidades (`328 m²`), pre-1994, 2 CEE |
| **10** | **INVERSO** | Bco. Erques *(42,6 m)* | **VV `A-38-4-0009267`** | `SRPT-1` | `38001A01100444` | 1999 | VV `0009267` | **SÍ (D)** | [Res.](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura/casos/Informe_Corredor_18_EENNPP.pdf) | Residencia acabada (`274 m²`) fuera de ENP; CEE vigente |

<div class="card-grid">
  <div class="case-card">
    <div class="card-head risk-med">Barranco del Infierno — Villa Diana (38001A00400123)</div>
    <img src="../../coastal_corridor/enp_44_reportajes/img/38001A00400123_streetview.jpg" alt="Villa Diana Street View">
    <div class="card-body">Muro opaco y barrera de acceso (Street View mayo 2026) ocultando vivienda de <code>344 m²</code> y piscina de <code>46,5 m²</code> bajo etiqueta agraria.</div>
  </div>
  <div class="case-card">
    <div class="card-head risk-teal">Barranco de Erques — Finca con piscina (38001A01100074)</div>
    <img src="../../coastal_corridor/enp_44_reportajes/img/38001A01100074_vista_3d.jpg" alt="38001A01100074 3D">
    <div class="card-body">Tres volúmenes residenciales y piscina (1993) enclavados entre invernaderos de platanera dentro del Paisaje Protegido (<code>0</code> CEE oficiales).</div>
  </div>
</div>

<!-- pagebreak -->
# Capítulo 4 — Conclusiones Operativas y Recomendaciones

```{=latex}
\begin{center}
\includegraphics[width=0.95\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_legal_timeline.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura 4.1: Hitos normativos de Canarias (1994–2021) utilizados como criterios de auditoría temporal y documental en 2026.}
\end{center}
```
## 4.1 Conclusiones técnicas principales

1. **Presión territorial demostrada a doble escala:** La expansión edificada detectada por satélite en Tenerife (`+245 ha` entre 2017 y 2025) se concentra en el Sur y se traduce sobre el terreno en tres fenómenos medibles: `420` fincas agrarias con piscina, `2.535` construcciones sin catastrar en Suelo Rústico costero y explotaciones turísticas activas en el borde o interior de Espacios Naturales Protegidos.
2. **Eficacia del enfoque de doble flujo:** Combinar el barrido aéreo (Flujo Directo) con el rastreo desde el mercado turístico (Flujo Inverso) elimina los puntos ciegos de cada método por separado. Mientras el flujo directo aisló ampliaciones sin piscina (`38006A00200016`) y grandes villas agrarias con piscina (`38001A00400128`), el flujo inverso destapó viviendas pos-1994 sin piscina (*Casa Martin* y *Tenplata*) y alojamientos boutique (*Jardines de Ifonche*).
3. **El Registro Oficial de CEE como prueba objetiva:** El cruce gratuito contra los `402.363` expedientes públicos del Gobierno de Canarias separa de forma limpia el parque regularizado del irregular: **el 100 % (8/8) de los casos con alertas carecen de CEE inscrito**, frente al **100 % (3/3)** de las parcelas conformes, que sí cuentan con certificados vigentes (`D`, `E`, `G`).
4. **Imprescindibilidad de la verificación visual y parcelaria:** La depuración visual eliminó 56 falsos positivos (solapes urbanos `SUC` y desfases de geocodificación), garantizando que únicamente se eleven a informe los expedientes con base probatoria sólida.

## 4.2 Recomendaciones operativas para la inspección

- **Prioridad inmediata (obras pos-1994 y ausencia de registro/CEE):** Iniciar comprobación documental y visita de inspección sobre **Casa Martin** (`38006A00200020`, `1995`, sin VV ni CEE, bloque visto), **Tenplata** (`38001A01100082`, `2002`, discrepancia de parcela respecto a `A-38-4-0003832` y CEE `#398765`, anexo metálico sin catastrar) y **Jardines de Ifonche** (`002400200CS31C`, sin inscripción VV ni *Casa Rural*, sin CEE).
- **Regularización catastral y control de uso turístico en fincas pre-1994:** Cotejar licencias originales y posible explotación turística en **Hacienda Lomo Cardón** (`38001A00400128`, `636 m²` vivienda + `126 m²` piscina bajo etiqueta agraria y anuncio Vrbo) y **Villa Diana** (`38001A00400123`), así como verificar mediante fotografía aérea histórica la fecha del ala de `358 m²` de **Montaña de Guaza** (`38006A00200016`).
- **Mejora de datos públicos:** Comunicar a la Dirección General de Ordenación Turística las desviaciones sistemáticas de geocodificación detectadas en el Registro VV (p. ej., los 9 expedientes de *Bungalows Tamaragua* situados sobre la ladera protegida de Montaña de Guaza) y exigir la referencia catastral completa de 20 caracteres en toda declaración responsable turística, enlazada automáticamente al Registro de CEE.

## 4.3 Cautela especial sobre el Suelo Rústico de Asentamiento Rural (`SRAR`) y Protección Agraria (`SRPA`)

Mención aparte merece la categoría de **Suelo Rústico de Asentamiento Rural (`SRAR` / `SRAS`, Art. 35–36 de la *Ley 4/2017*)** —así como las viviendas vinculadas a explotaciones en **Protección Agraria (`SRPA`)**—. Su finalidad legal es estrictamente social y productiva: permitir que pequeñas comunidades rurales residan en suelo rústico por necesidad de proximidad a las labores agrícolas tradicionales. Sin embargo, nuestro cruce espacial de establecimientos turísticos no-VV (Anexo I) demuestra que **`36` de los `45` alojamientos reglados en Suelo Rústico (`80,0 %`)** se concentran precisamente en **`SRAR` (`25`, 23 Casas Rurales)** y **`SRPA` (`11`, 8 Casas Rurales y 3 Hoteles Rurales)**. Sin un control estricto de la vinculación agraria y de la capacidad de carga, esta excepción legal puede desvirtuarse como puerta trasera para la terciarización turística mediante *Casas Rurales* y *Viviendas Vacacionales*.

<!-- pagebreak -->

<div class="annex-compact" markdown="1">
# Anexo I — Clasificación de Alojamientos Turísticos y Estadísticas por Clase de Suelo (`SRXX`)

## A1.1 Estructura del Registro General Turístico de Canarias

La normativa turística de Canarias (*Ley 7/1995*, *Decreto 142/2010* y *Decreto 113/2015*) agrupa los establecimientos alojativos en dos grandes modalidades, que el portal de datos abiertos (`datos.canarias.es`) publica en **tres ficheros CSV diferenciados** por volumen y régimen jurídico:

| Conjunto oficial (`datos.canarias.es`) | Registros Canarias | Registros Tenerife | Tipologías incluidas | Régimen principal |
| :--- | ---: | ---: | :--- | :--- |
| **1. Establecimientos Hoteleros** | `850` | `258` *(geocod.)* | Hotel, Hotel Urbano, Hotel Rural, Hotel Emblemático, Pensión | Establecimientos con servicios hoteleros y clasificación por estrellas |
| **2. Extrahoteleros *sin* VV** | `2.798` | `404` *(geocod.)* | Apartamento turístico, Casa Rural, Villa, Vivienda Turística, Casa Emblemática, Medio Rural | Alojamientos extrahoteleros comerciales y turismo rural regulado |
| **3. Extrahoteleros *con* VV (Vivienda Vacacional)** | `> 60.000` | **`30.416`** | Vivienda Vacacional (`VV`) | Viviendas residenciales cedidas temporalmente por declaración responsable (*Decreto 113/2015*) |

> **¿Por qué se separa «sin VV» y «VV»?** Porque las Viviendas Vacacionales representan más del 90 % del total de expedientes del Registro; separarlas permite analizar de forma diferenciada el alojamiento rural y hotelero clásico frente a la vivienda vacacional residencial.

## A1.2 Viviendas Vacacionales (`VV`) en Tenerife (`30.416` registros)

| Ámbito territorial (cruce espacial `EPSG:4083`) | Viviendas Vacacionales (`VV`) | Porcentaje |
| :--- | ---: | ---: |
| Total inscritas en la isla de Tenerife | **30.416** | 100,0 % |
| Dentro de Espacios Naturales Protegidos de Tenerife (`EENNPP`) | **208** | 0,68 % |
| En Suelo Rústico del corredor costero (12 municipios, banda `2,5 km`) | **176** | 0,58 % |

## A1.3 Alojamientos no-VV (*Extrahoteleros sin VV* + *Hoteleros*) por Clase de Suelo (`SRXX`)

```{=latex}
\begin{center}
\includegraphics[width=0.84\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_novv_srxx_chart.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura A1.1: Distribución de los 45 establecimientos hoteleros y extrahoteleros (sin VV) ubicados sobre Suelo Rústico en Tenerife, desglosados por subcategoría \texttt{SRXX} y tipología.}
\end{center}
```
El cruce espacial de los **`662`** establecimientos no-VV geocodificados de Tenerife frente a las `15` capas municipales SIPU `CLA.shp` (`3.668` polígonos), `eennpp.shp` y `190.394` parcelas catastrales arroja el siguiente desglose:

| Tipología | `SRAR` | `SRPA` | `SRPC` | `SRPI` | `SRPN` | `SRPP` | `SRPT` | `SU` | `SUNP/SUS` | Sin SIPU local* | Total |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Casa Rural** | **23** | **8** | **1** | 0 | **1** | **3** | **1** | 28 | 0 | 81 | **146** |
| **Hotel Rural** | **1** | **3** | 0 | 0 | **1** | 0 | 0 | 6 | 0 | 11 | **22** |
| **Pensión** | 0 | 0 | 0 | 0 | 0 | 0 | **1** | 28 | 0 | 18 | **47** |
| **Vivienda Turística** | **1** | 0 | 0 | **1** | 0 | 0 | 0 | 5 | 0 | 4 | **11** |
| **Apartamento** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 142 | 7 | 23 | **172** |
| **Hotel** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 | 21 | 73 | **214** |
| **Hotel Urbano / Emblem. / Casa Emblem. / Villa** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 25 | 1 | 24 | **50** |
| **Total Tenerife** | **25** | **11** | **1** | **1** | **2** | **3** | **2** | **354** | **29** | **234** | **662** |

*\*Nota: Los `234` establecimientos sin SIPU local se sitúan en municipios del Norte de Tenerife fuera de los 12 municipios del corredor costero analizado (`45` establecimientos en total se localizan en `SR*` y `21` dentro de `EENNPP`, destacando `11` en el Parque Rural de Teno y `1` Casa Rural —Altos Cruz de Tea— en Montaña Colorada, `SRPN`).*

**Lectura clave y cautela en `SRAR` / `SRPA`:** El **100 %** de los hoteles convencionales y apartamentos turísticos del corredor costero se asientan en suelo urbano o urbanizable (`SU`/`SUNP`); la presencia reglada en Suelo Rústico (`45` casos) corresponde casi exclusivamente a **Casas Rurales (`37`)** y **Hoteles Rurales (`5`)**, con un **`80,0 %` (`36/45`)** concentrado en **`SRAR`** (*Asentamiento Rural*, `25`) y **`SRPA`** (*Protección Agraria*, `11`). Dado que el asentamiento rural existe para facilitar la residencia de pequeñas comunidades ligadas al trabajo agrícola, estas categorías deben vigilarse con especial cautela frente a su posible abuso como vía de implantación de *Casas Rurales* y *Viviendas Vacacionales*.

</div>

<!-- pagebreak -->

<div class="annex-compact" markdown="1">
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

```{=latex}
\begin{center}
\includegraphics[width=0.86\linewidth]{C:/dev/QGIS-testing/QGIS_projects/urban_aerial_police/final_report/figures/fig_risk_breakdown.pdf}\\[3pt]
{\footnotesize\itshape\color{slatemuted} Figura A2.1: Composición aditiva de la puntuación de riesgo (0–100) en los cinco casos representativos y efecto de las reglas de depuración por control visual.}
\end{center}
```
| Caso verificado | Desglose de puntos | Puntuación final |
| :--- | :--- | ---: |
| **Casa Martin** (`38006A00200020`, Guaza) | Perímetro `SRPA-1` (`+10`) + `SHADOW_VV` (`+25`) + `AGRI_DISGUISE` (`+20`) + `POST_1994` (`+20`, 1995) + `CONFIRMED_UNFINISHED` (`+15`) | **90** |
| **Tenplata** (`38001A01100082` / `00096`, Erques) | Interior ENP (`+25`) + inscrito (`0`) + `AGRI_DISGUISE` (`+20`) + `POST_1994` (`+20`, 2002/2006) + `CONFIRMED_UNFINISHED` (`+15`) | **80** |
| **Jardines de Ifonche** (`002400200CS31C`, Infierno) | Perímetro `SRPN` (`+10`) + `SHADOW_VV` (`+25`) + residencial 1900 (`0`) + acabado (`0`) | **35** |
| **Villa del Sol** (*Caldera del Rey*, pin erróneo) | Descartado visualmente (invernaderos de platanera) → `suspected_misplaced_pin` | **15** |
| **Edificio Flamingo** (*Palm-Mar*, borde Guaza) | Bloque urbano `SUC` → `urban_boundary_overlap` | **10** |

</div>

<!-- pagebreak -->
# Anexo III — Glosario de Siglas y Términos Técnicos

<div class="glossary-compact" markdown="1">

Glosario alfabético en lenguaje claro de las siglas, formatos, organismos, categorías urbanísticas y tecnologías utilizados a lo largo del informe.

| Sigla / Término | Significado y explicación breve |
| :--- | :--- |
| **API** | *Application Programming Interface*. Canal técnico estandarizado que permite a un programa consultar datos oficiales o mapas automáticamente (p. ej., Catastro OVC o Google Maps Places). |
| **CEE** | **Certificado de Eficiencia Energética**. Documento técnico oficial obligatorio (*RD 390/2021*) que califica de la `A` (más eficiente) a la `G` (menos eficiente) el consumo energético de una vivienda en venta o alquiler turístico. |
| **CKAN** | Plataforma de software libre empleada por el portal `datos.canarias.es` y SITCAN para publicar y consultar catálogos de datos abiertos. |
| **CLA** | Capa cartográfica de **Clasificación del Suelo** del planeamiento urbanístico municipal en el formato oficial SIPU de Canarias (distingue Suelo Urbano, Urbanizable y categorías de Suelo Rústico `SR*`). |
| **CRS / EPSG:4083** | *Coordinate Reference System*. Sistema de referencia geográfico oficial de Canarias (`REGCAN95 / UTM zona 28N`, código `EPSG:4083`) en el que todas las mediciones se expresan en metros reales. |
| **CSV** | *Comma-Separated Values*. Archivo de texto plano con tablas de datos (filas y columnas separadas por comas o punto y coma), compatible con Excel, Python y bases de datos. |
| **DEM / MDT** | *Digital Elevation Model* (Modelo Digital del Terreno). Malla de altitudes del relieve utilizada para generar las vistas topográficas tridimensionales a escala real 1:1. |
| **DINOv2** | Modelo de visión artificial auto-supervisado (Meta AI) usado en Fase 2 para reconocer patrones visuales de cubiertas edificadas sobre ortofotos aéreas. |
| **EENNPP / ENP** | **Espacios Naturales Protegidos** de Canarias (Parques Nacionales, Naturales y Rurales, Reservas Naturales Integrales y Especiales, Monumentos Naturales, Paisajes Protegidos y Sitios de Interés Científico). |
| **GEE** | **Google Earth Engine**. Plataforma en la nube para análisis satelital masivo empleada en el Capítulo 1 para medir la expansión rural → urbana de Tenerife (2017–2025). |
| **GML** | *Geography Markup Language*. Formato XML estándar europeo usado por el Catastro INSPIRE para distribuir geometrías de parcelas y edificios. |
| **GPKG** | **GeoPackage**. Formato moderno de archivo geoespacial basado en SQLite capaz de almacenar múltiples capas vectoriales (puntos, polígonos y atributos) en un único fichero para QGIS. |
| **GRAFCAN** | **Cartográfica de Canarias, S.A.** Empresa pública del Gobierno de Canarias responsable de la ortofoto oficial (`12,5 cm/píxel`), el visor IDECanarias y el callejero. |
| **HSV** | *Hue, Saturation, Value* (Tono, Saturación, Brillo). Espacio de color usado en Fase 0b para detectar con precisión láminas de agua azul de piscinas sobre fotografía aérea. |
| **INSPIRE** | Directiva europea (*2007/2/CE*) que armoniza la cartografía pública en Europa; el Catastro español publica sus huellas de edificios y parcelas bajo este estándar. |
| **JSON** | *JavaScript Object Notation*. Formato estructurado de texto ligero usado para almacenar respuestas de APIs, cachés locales y metadatos del proyecto. |
| **`lcons` / `lrcdnp`** | Bloques internos de la consulta catastral (`Consulta_DNPRC`): `lcons` desglosa cada unidad constructiva de una finca (`VIVIENDA`, `ALMACÉN`, `DEPORTIVO`), y `lrcdnp` lista las subunidades en edificios con división horizontal. |
| **OTA** | *Online Travel Agency* (agencia de viajes o portal de reservas online, como Booking.com, Airbnb, Vrbo, Despegar o agregadores como Bluepillow). |
| **OVC** | **Oficina Virtual del Catastro** (Sede Electrónica del Catastro). Servicio oficial del Ministerio de Hacienda que devuelve el uso fiscal, año de construcción, dirección y desglose `lcons` de cualquier referencia catastral. |
| **PGO** | **Plan General de Ordenación**. Instrumento principal de planeamiento urbanístico municipal que define qué se puede construir en cada parcela. |
| **PostGIS** | Extensión espacial de la base de datos **PostgreSQL** que permite ejecutar cruces geométricos (`ST_Within`, `ST_DWithin`, distancias y áreas) sobre decenas de miles de registros en segundos. |
| **QGIS** | Sistema de Información Geográfica (SIG) de código abierto empleado para visualizar capas, consultar fichas interactivas y coordinar la revisión territorial. |
| **RCEE** | **Registro de Certificados de Eficiencia Energética de Edificios de Canarias**, mantenido por la Dirección General de Energía y publicado como dato abierto (`rcee.csv`). |
| **REFCAT** | **Referencia Catastral**. Código alfanumérico oficial único que identifica cada parcela (14 caracteres) o unidad inmobiliaria (20 caracteres) en España. |
| **SAM 2.1** | *Segment Anything Model 2.1* (Meta AI). Modelo de segmentación de imágenes que traza contornos precisos de cubiertas no catastradas a partir de los mapas de probabilidad de DINOv2. |
| **SIPU** | **Sistema de Información de Planeamiento Urbanístico de Canarias**. Repositorio oficial de planeamiento municipal homogeneizado distribuido a través de SITCAN. |
| **SRAR / SRPA / SRPC / SRPI / SRPN / SRPP / SRPT** | Subcategorías de **Suelo Rústico (`SR*`)** en Canarias: **SRAR** (Asentamiento Rural), **SRPA** (Protección Agraria), **SRPC** (Protección Costera), **SRPI** (Protección de Infraestructuras), **SRPN** (Protección Natural), **SRPP** (Protección Paisajística) y **SRPT** (Protección Territorial). |
| **SUC / SUNP / SUSNO** | Categorías de suelo no rústico: **SUC** (Suelo Urbano Consolidado), **SUNP** (Suelo Urbanizable No Programado) y **SUSNO** (Suelo Urbanizable Sectorizado No Ordenado). |
| **VLM** | *Vision-Language Model* (modelo multimodal visión-lenguaje, como Gemini) capaz de examinar imágenes aéreas y razonar en texto si una detección es una vivienda, un almacén o un falso positivo. |
| **VRT** | *GDAL Virtual Raster*. Índice ligero que agrupa miles de teselas de ortofoto en un único mosaico virtual continuo sin duplicar archivos en disco. |
| **VV** | **Vivienda Vacacional**. Vivienda particular cedida temporalmente con fines turísticos bajo el *Decreto 113/2015* de Canarias. |

</div>

<!-- pagebreak -->

<div class="annex-compact" markdown="1">
# Anexo IV — Marco Normativo, Bibliografía y Stack Tecnológico

<div class="web-callout">
  <strong>Portal web de consulta y descarga de expedientes:</strong> Todos los dosieres individuales en PDF, mapas interactivos y resúmenes de esta auditoría están disponibles en
  <a href="https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura">https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura</a>.
</div>

## A4.1 Marco normativo de referencia (Estatal y Canario)

1. **Ley 12/1994, de 19 de diciembre, de Espacios Naturales de Canarias** (BOC n.º 157, 24/12/1994). Define la Red Canaria de Espacios Naturales Protegidos (`EENNPP`) y marca el hito temporal clave (`1994`) para distinguir edificaciones preexistentes de obras posteriores en suelo protegido.
2. **Ley 7/1995, de 6 de abril, de Ordenación del Turismo de Canarias** y **Decreto 142/2010, de 4 de octubre** (Reglamento de la Actividad Turística de Alojamiento). Establecen las modalidades hotelera y extrahotelera y el Registro General Turístico.
3. **Decreto 117/2006, de 1 de agosto**, por el que se regulan las condiciones de habitabilidad de las viviendas en Canarias (Anexo I: superficie útil mínima de referencia `25 m²`).
4. **Decreto 113/2015, de 22 de mayo**, por el que se aprueba el Reglamento de las viviendas vacacionales de la Comunidad Autónoma de Canarias (exigencia de declaración responsable, inscripción y cumplimiento de habitabilidad y normativa sectorial).
5. **Ley 4/2017, de 13 de julio, del Suelo y de los Espacios Naturales Protegidos de Canarias** (y **Decreto 183/2018**, Reglamento de Gestión y Ejecución del Planeamiento). Marco vigente de clasificación del Suelo Rústico (`SR*`), usos admisibles y disciplina urbanística.
6. **Real Decreto 390/2021, de 1 de junio**, por el que se aprueba el procedimiento básico para la certificación de la eficiencia energética de los edificios (obligatoriedad de CEE inscrito en el registro autonómico para viviendas en venta o alquiler).
7. **Sentencia del Tribunal Superior de Justicia de Canarias (TSJC) de 25 de abril de 2014**, por la que se anula el PGO de Arona de 2011 y recobra vigencia el PGO de Arona de 1994.

## A4.2 Fuentes de datos oficiales y portales públicos

- **Dirección General del Catastro (Ministerio de Hacienda):** Descarga masiva INSPIRE (`CadastralParcel` y `Building` / `BuildingPart` en GML) y servicio web oficial `OVC Consulta_DNPRC` (`sedecatastro.gob.es`).
- **GRAFCAN / IDECanarias / SITCAN:** Ortofoto oficial de Tenerife a `12,5 cm/píxel` (`OrtoExpress`), Callejero WMS, Red Canaria de Espacios Naturales Protegidos (`eennpp.shp`) y planeamiento municipal homogeneizado SIPU (`CLA.shp`, `opendata.sitcan.es`).
- **Portal de Datos Abiertos del Gobierno de Canarias (`datos.canarias.es`):**
  - *Establecimientos extrahoteleros de tipología vivienda vacacional inscritos en el Registro General Turístico de Canarias* (`30.416` filas en Tenerife).
  - *Establecimientos extrahoteleros sin viviendas vacacionales* (`2.798` filas en Canarias).
  - *Establecimientos hoteleros inscritos en el Registro General Turístico* (`850` filas en Canarias).
  - *Certificados de eficiencia energética de edificios de Canarias* (`rcee.csv`, `402.363` expedientes; `166.869` en Tenerife).
- **Google Maps Platform:** *Places API (New)* (`searchNearby`), *Street View Static API* (imágenes exteriores de 2024–2026) y *Maps Static API*.
- **Google Earth Engine & ESA:** `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` (2017–2025, 64-D, 10 m), Sentinel-2 RGB, *ESA WorldCover v200* y elevación AWS Terrarium (`z=14`).

## A4.3 Referencias técnicas y modelos de Inteligencia Artificial

- **Oquab, M. et al. (2023/2024):** *DINOv2: Learning Robust Visual Features without Supervision* (Meta AI; variante `dinov2-with-registers-large`).
- **Ravi, N. et al. (2024):** *SAM 2: Segment Anything in Images and Videos* (Meta AI; variante `SAM 2.1` para delineación de cubiertas no catastradas).
- **Google DeepMind (2025/2026):** Familia multimodal **Gemini** (`gemini-3.5-flash-lite` para clasificación visual de tarjetas duales en Fase 3, frente a línea base local `Qwen2.5-VL-7B-Instruct`).

## A4.4 Stack tecnológico y reproducibilidad

| Capa | Herramientas y versiones utilizadas |
| :--- | :--- |
| **SIG y visualización** | QGIS Desktop `3.44.8` LTR (PyQGIS), GeoPackage (`GPKG`), GDAL/OGR `3.12.3` (`ogr2ogr`, `gdalbuildvrt`), PROJ (`EPSG:4083` / `EPSG:32628`) |
| **Base de datos espacial** | PostgreSQL `18` + PostGIS `3.6` (`urban_aerial_police.tenerife_coast`, índices `GIST`, 12 tablas y 4 vistas SQL) |
| **Python y geoprocesamiento** | Python `3.12`, GeoPandas, Shapely, Rasterio, NumPy, SciPy, Pandas, Pillow, PyVista (modelos 3D topográficos) |
| **IA y teledetección** | Google Earth Engine, PyTorch, DINOv2, SAM 2.1, Gemini API, OpenCV/HSV (escáner de piscinas) |
| **Maquetación y entrega** | Markdown modular con preprocesador `{{include: ...}}` (`final_report/build_final_report.py`), **Pandoc 3.7 + XeLaTeX** (`Latin Modern Roman` + `microtype` + gráficos vectoriales) y portal web GitHub Pages |

</div>
<div class="personal-page">
  <div class="personal-badge">Espacio Reservado · Redacción del Autor</div>
  <h1 class="personal-title">Conclusiones Personales</h1>
  <p class="personal-lead">
    <strong>Recordatorio para el autor:</strong> sustituye este bloque antes de la entrega definitiva por tu valoración personal sobre el alcance del trabajo, las dificultades prácticas encontradas (planeamiento anulado de Arona, desfase catastral, geocodificación turística y control visual) y tu reflexión sobre la gestión del suelo rústico protegido en Tenerife.
  </p>

  <div class="personal-box">
    <h3>Puntos sugeridos para completar</h3>
    <ul>
      <li><strong>Valoración del fenómeno territorial:</strong> qué te llamó más la atención al cruzar la expansión satelital 2017–2025 con los casos reales en Barranco del Infierno, Barranco de Erques y Montaña de Guaza.</li>
      <li><strong>Lección metodológica personal:</strong> por qué el enfoque de doble flujo y la verificación humana a pie de calle marcaron la diferencia frente a la detección automática aislada.</li>
      <li><strong>Reflexión institucional y ética:</strong> equilibrio entre el derecho de propiedad, la economía rural/turística y la conservación efectiva de los Espacios Naturales Protegidos de Canarias.</li>
      <li><strong>Líneas futuras personales:</strong> cómo escalarías esta herramienta al resto de la isla o al conjunto del archipiélago canario.</li>
    </ul>
  </div>

  <div class="personal-notes-area">
    <em>[ Espacio reservado para tus conclusiones personales — editar en <code>final_report/chapters/05_conclusiones_personales.md</code> y recompilar con <code>build_final_report.py</code> ]</em>
  </div>
</div>
