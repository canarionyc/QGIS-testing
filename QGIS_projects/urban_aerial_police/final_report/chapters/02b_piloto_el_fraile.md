# Capítulo 3 — Piloto Diagnóstico en El Fraile (Arona): Trampas Legales, Parcelaciones, Validación IA y Mercado Turístico

Antes de escalar la auditoría a los 12 municipios costeros, el piloto de **El Fraile (Arona)** permitió descubrir anomalías territoriales, jurídicas, catastrales, registrales y turísticas clave que estructuran el sistema completo. En todo el informe se emplea la **Referencia Catastral (`REFCAT`)** como identificador único preferente de cada finca.

## 3.1 Trampas jurídicas y paradojas catastrales verificadas

- **Reviviscencia del PGO de Arona de 1994:** La sentencia del **TSJC de 25 de abril de 2014** anuló íntegramente el PGO de 2011, devolviendo vigencia al **PGO de 1994**. En la capa homogeneizada SIPU 2.1, `SRPA-1` traduce el antiguo `SNU 16a` (*Interés Agrícola*). En las bandas de protección de infraestructuras (`SRPI`, `187` edificios con solape en Arona), la cartografía real sobre ortofoto prevalece sobre esquinas CAD esquemáticas de 1994 (ver Figura 3.1, óvalo B).
- **Paradoja Catastro frente a Registro de la Propiedad:** Aunque las viviendas sin licencia en Suelo Rústico no pueden inscribirse en el Registro de la Propiedad, el Catastro fiscal sí las cartografía y tributa: en Arona afloran **`3.065` edificios en `SR*`**, de los cuales **`2.452` (`80,0 %`)** constan ya como residenciales (`296` en el entorno inmediato de El Fraile). No obstante, el Catastro es una foto fija fiscal que también contiene etiquetas obsoletas (p. ej., `38006A00400277`, rotulada como residencial pese a presentar aspecto de nave y acopios).
- **Piscinas («albercas») codificadas como edificios y VV sobre `SRPA-1` (`002200800CS30B`):** En *C/ Trujillo 2* (1997), una piscina con forma orgánica/riñón de `20,3 m²` figura fusionada dentro del edificio residencial en Catastro INSPIRE (`DEPORTIVO 19 m²`, `0` plantas sobre rasante), ejemplo de la picaresca histórica de declarar piscinas recreativas como *albercas* agrícolas. El cruce turístico revela además que esta finca sobre `SRPA-1` cuenta con inscripción oficial de Vivienda Vacacional (**`VV-38-4-0090803`**, *Angel*, `6` plazas) y `1` CEE registrado — [ver `002200800CS30B` en Hallazgos](#hl-002200800CS30B).

![Mapa diagnóstico en El Fraile: Catastro sobre Suelo Rústico y Ortofoto](../../PoC_Arona_ElFraile_Catastro_SR.png)
*Figura 3.1: Piloto diagnóstico en El Fraile (Arona). Leyenda cromática: fondo ocre/amarillo = Suelo Rústico de Protección Agraria (SRPA-1); verde/cian = Suelo Urbano y Urbanizable (SUC/SUSNO); morado = banda de protección viaria (SRPI); contornos rojos/azules = edificios en Catastro. Óvalos: edificaciones consolidadas sobre SRPA-1 (A), solape de banda viaria SRPI (B) y complejos sin cartografiar en Catastro (C).*

<!-- pagebreak -->

## 3.2 Parcelaciones informales y contraste con el Registro de la Propiedad

Un fenómeno crítico en el entorno de **Estrella del Sur** (`SRPA-1`) es la división de hecho de grandes fincas rústicas indivisas (`38006A00400359` de `8.830 m²`, `38006A00400384` de `4.846 m²`, `38006A00400356` de `12.625 m²` y `38006A00400358` de `16.146 m²`) mediante calles privadas pavimentadas, muros de cerramiento, múltiples chalets y piscinas, detectables de forma determinista por anomalía de cardinalidad (`área > 3.000 m²` y `>= 2` viviendas) — [ver `38006A00400359` en Hallazgos](#hl-38006A00400359).

Al superponer la capa oficial de **Registro de la Propiedad de GRAFCAN (`FincasReg`)** sobre el mapa topográfico (Figura 3.2) se obtiene un indicio cartográfico revelador de **parcelación urbanística informal** (*Arts. 79–80 Ley 4/2017* y *Art. 28 TRLSRU*):

- **Lectura de la capa registral (`FincasReg` y *Ley 13/2015*):** Los puntos corresponden a la base gráfica histórica (*Geobase*, anterior a la *Ley 13/2015*), donde **amarillo = `Validada`** y **rojo = `Provisional`**, mientras que toda segregación o reparcelación legal posterior a noviembre de 2015 debe constar obligatoriamente como **polígono georreferenciado GML** en la capa `Fincas inscritas (posteriores a la Ley 13/2015)`.
- **Contraste visual directo a ambos lados del Barranco de las Galletas:** Al este del barranco (*C/ Trujillo*), **cada vivienda posee su propio punto amarillo registral** (`01074461`, `01074463`, `01074538`, `01074540`, `01074523`). En cambio, al oeste (sobre `SRPA-1`), **un único punto amarillo (`01010673`)** cubre toda la manzana urbanizada de las calles *Lacón, Rejano, Alfaque, Alpende y Cotevo* (`38006A00400359` / `38006A00400356`), **un único punto amarillo (`01018169`)** abarca el núcleo colindante (`38006A00400384`) y **un único punto rojo provisional (`01017827`)** engloba la manzana de chalets de *C/ Doctor Crespo* (`38006A00400358`), con **cero polígonos inscritos pos-Ley 13/2015**.
- **Cadena probatoria en tres capas:** La combinación de **(1) red viaria y parcelación física en ortofoto y pie de calle** (Figura 3.2 derecha: muros opacos de ~`4 m`, acometida eléctrica y chalets con placas de *C/ Lacón* y *C/ Alpende* sobre `38006A00400359`), **(2) finca matriz única en Catastro** y **(3) ausencia de fincas segregadas en el Registro de la Propiedad** apunta a ventas mediante *cuotas indivisas* (*proindiviso*) o contratos privados para sortear la prohibición de segregar sin licencia; su acreditación jurídica definitiva se completa solicitando la *Nota Simple* de las fincas matriz (`01010673`, `01018169`, `01017827`).

<div class="rp-pair"></div>

<!-- pagebreak -->

## 3.3 Complejo `38006A00400280` (Camping Nauta) y validación VLM (`191` tarjetas)

El mayor bloque de obra no cartografiada en El Fraile corresponde a la parcela única **`38006A00400280`** (`65.709 m²`, *Cl. Braulio Lorenzo, Cañada Blanca, Arona*, *Camping Nauta*), que integra en una misma finca tanto el complejo deportivo-recreativo del cuadrante suroeste (`SRPT`, con la piscina en forma de trébol y las pistas deportivas) como el parque de caravanas y bungalows de la mitad norte y este (`SRPA-1`).

En la consulta oficial a Catastro OVC (`Consulta_DNPRC`) la parcela figura desde **`1988`** como *"Parcela construida sin división horizontal"* con uso principal **`Deportivo`** y **`5.867 m²`** tributados repartidos en `11` unidades constructivas —y **`0 m²` de uso `VIVIENDA`**:

| Uso catastral (`lcons` OVC) | Tipología declarada | Unidades | Superficie (`m²`) |
| :--- | :--- | ---: | ---: |
| **`DEPORTIVO`** | Deportes al aire libre (pistas `2.000 m²`, piscina en trébol `811 m²`, piscina infantil `111 m²`) | 3 | **2.922** |
| **`AGRARIO`** | Obras de urbanización y jardinería | 1 | **1.705** |
| **`ALMACEN`** | Anejos y locales en estructura (`120` + `4 × 155 m²`) | 5 | **740** |
| **`OCIO HOSTEL.`** | Hostelería y restauración | 1 | **410** |
| **`OFICINA`** | Oficinas / recepción | 1 | **90** |
| **Total oficial Catastro OVC** | **Uso principal: `Deportivo` (`1988`) — `0 m²` `VIVIENDA`** | **11** | **5.867** |

Sin embargo, al segmentar la mitad este (`SRPA-1`) mediante máximos locales `5×5` se aislaron **`32` cubiertas no catastradas (`4.150,1 m²`)** correspondientes a bungalows y caravanas estáticas, junto con **`4` anuncios activos de alquiler vacacional** detectados en Google Maps dentro de la propia parcela `38006A00400280` con **`0` VV** y **`0` CEE** — [ver `38006A00400280` en Hallazgos](#hl-38006A00400280):

- **SunWaveTenerife** (`SRPA-1`, `0` VV, `0` CEE): [sunwavetenerife.com](https://sunwavetenerife.com/) · [Google Maps](https://maps.google.com/?cid=5458979114629843242)
- **Casa Soleada** (`SRPT`, `0` VV, `0` CEE): [stays.dogfriendlyretreats.com/.../casa-soleada-433887](https://stays.dogfriendlyretreats.com/hotel/arona/casa-soleada-433887) · [BluePillow (Two-Bedroom House)](https://www.bluepillow.com/search/6398ec31c551970d3c748ae1) · [Google Maps](https://maps.google.com/?cid=2386390235524678870)
- **Private Paradise on cozy Campsite, Jacuzzi, Netflix** (`SRPT`, `0` VV, `0` CEE): [Google Maps](https://maps.google.com/?cid=13189218539343941267)
- *(Nota cartográfica: el marcador general de [campingnauta.es](https://campingnauta.es/) en Google Maps cae `28 m` al oeste, sobre la parcela colindante `38006A00300198`, registrada en Catastro como `12.365 m²` de `PASTOS` con `0 m²` construidos).*

![Ortofoto anotada de la parcela 38006A00400280 Camping Nauta en El Fraile](../figures/fig_elfraile_camping_nauta_38006A00400280.jpg)
*Figura 3.3: Parcela única `38006A00400280` (`65.709 m²`, contorno amarillo) en El Fraile (Arona). En el cuadrante suroeste (`SRPT`) se ubican la piscina en trébol (`811 m²`), pistas deportivas (`2.000 m²`) y edificio principal (`1988`); en la mitad este (`SRPA-1`), los contornos rojos muestran las `32` cubiertas de bungalows y caravanas estáticas no cartografiadas en Catastro.*

| Métrica de validación en El Fraile (`191` detecciones `strict_p90`) | `vivienda` | `almacen_o_cobertizo` | `no_edificacion_fp` |
| :--- | ---: | ---: | ---: |
| Polígonos clasificados por Gemini v3 (`74,3 s`, 0 fallos) | **67** (`13.519 m²`) | **61** (`6.844 m²`) | **63** (`33,0 %` FP filtrados) |
| Presencia de piscina/jacuzzi `>= 2,5 m²` en `25 m` (**separación `4,5×`**) | **40 (`59,7 %`)** | **8 (`13,1 %`)** | `17` *(incl. 5 piscinas HSV)* |

En la comparativa sobre `N = 70` tarjetas duales (`896×448 px`, 6-shot), **`Gemini 3.5 Flash-Lite`** fue ~`15×` más rápido que **`Qwen2.5-VL-7B`** local en RTX 5070 (`74,3 s` frente a `~16 s/tarjeta`) y alcanzó **`10/10`** en el conjunto visual de control (`60,0 %` acuerdo 3 clases / `81,4 %` binario con el modelo local).

![Ejemplo técnico de tarjeta dual-view VLM para 38006A00400306 en El Fraile](../figures/fig_elfraile_vlm_card_38006A00400306.jpg)
*Figura 3.4: Tarjeta dual-view (`CLOSE-UP` + `CONTEXT`) correspondiente a la parcela `38006A00400306` (`254 m²` detectados sobre `SRPA-1`): cubierta plana pintada de verde y piscina circular de `3 m` (`5,6 m²`), pista contextual clave que permite al modelo VLM distinguir viviendas rurales de almacenes agrícolas.*

## 3.4 Auditoría turística (VV oficiales y Google Maps) en El Fraile `SRPA-1`

Al aplicar el cruce turístico al área piloto de El Fraile se constata que la presión alojativa ya opera activamente sobre Suelo Rústico agrario fuera de los EENNPP:

- **Registro Oficial de Viviendas Vacacionales:** Se contabilizan **`56` VV inscritas** en el entorno de El Fraile (`40` en `SUC` y **`16` directamente sobre `SRPA-1`**, sumando `104` plazas). De esas `16` VV en suelo rústico agrario, **`10` (`62,5 %`) carecen de CEE registrado** en su parcela, destacando bloques colectivos como `7408504CS3070N` (`6` VV, `29` plazas, `0` CEE) y las fincas `002301300CS30B` (`18` plazas, `0` CEE) y `002301100CS30B` (`12` plazas, `0` CEE), frente a fincas con CEE vigente como `002200800CS30B` (`1` CEE), `38006A00400533` (*Omanai 1–4*, `4` VV, `2` CEE) y `002300400CS30B` (*Palmavenza*, `2` CEE).
- **Barrido Google Maps *Places API* (`6` círculos, `480 m`):** Afloraron **`58` anuncios únicos** de alojamiento, de los cuales **`22` caen sobre Suelo Rústico (`SRPA-1` / `SRPT`)** y **`10` carecen de VV inscrita en `110 m` y de CEE**. Sobresalen **`4` anuncios de alquiler vacacional operando dentro de la parcela `38006A00400280`** (*Casa Soleada*, *Private Paradise on cozy Campsite*, *SunWaveTenerife*, con `0` VV y `0` CEE), además de viviendas en `SRPA-1` como `38006A00400433`, `38006A00400162` y `38006A00400284`.
