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

<!-- pagebreak -->

## A1.3 Alojamientos no-VV (*Extrahoteleros sin VV* + *Hoteleros*) por Clase de Suelo (`SRXX`)

![Alojamientos reglados no-VV en Suelo Rústico por categoría SRXX](../figures/fig_novv_srxx_chart.svg)
*Figura A1.1: Distribución de los 45 establecimientos hoteleros y extrahoteleros (sin VV) ubicados sobre Suelo Rústico en Tenerife, desglosados por subcategoría `SRXX` y tipología.*

El cruce espacial de los **`662`** establecimientos no-VV geocodificados de Tenerife frente a las `15` capas municipales SIPU `CLA.shp` disponibles localmente (`12` municipios del corredor costero más `3` municipios adicionales descargados en SIPU, p. ej., Tacoronte; `3.668` polígonos en total), `eennpp.shp` y `190.394` parcelas catastrales arroja el siguiente desglose:

| Tipología | `SRAR` | `SRPA` | `SRPC` | `SRPI` | `SRPN` | `SRPP` | `SRPT` | `SU` | `SUNP/SUS` | Sin SIPU* | Total |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Casa Rural** | **23** | **8** | **1** | 0 | **1** | **3** | **1** | 28 | 0 | 81 | **146** |
| **Hotel Rural** | **1** | **3** | 0 | 0 | **1** | 0 | 0 | 6 | 0 | 11 | **22** |
| **Pensión** | 0 | 0 | 0 | 0 | 0 | 0 | **1** | 28 | 0 | 18 | **47** |
| **Viv. Turística** | **1** | 0 | 0 | **1** | 0 | 0 | 0 | 5 | 0 | 4 | **11** |
| **Apartamento** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 142 | 7 | 23 | **172** |
| **Hotel** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 | 21 | 73 | **214** |
| **Otros (H. Urb./Embl./Villa)** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 25 | 1 | 24 | **50** |
| **Total Tenerife** | **25** | **11** | **1** | **1** | **2** | **3** | **2** | **354** | **29** | **234** | **662** |

*\*Nota: Los `234` establecimientos sin SIPU local se sitúan en municipios de Tenerife fuera de las 15 capas SIPU disponibles (`45` establecimientos en total se localizan en `SR*` y `21` dentro de `EENNPP`, destacando `11` en el Parque Rural de Teno y `1` Casa Rural —Altos Cruz de Tea— en Montaña Colorada, `SRPN`).*

**Lectura clave y cautela en `SRAR` / `SRPA`:** El **100 %** de los hoteles convencionales y apartamentos turísticos analizados se asientan en suelo urbano o urbanizable (`SU`/`SUNP`); la presencia reglada en Suelo Rústico (`45` casos) corresponde casi exclusivamente a **Casas Rurales (`37`)** y **Hoteles Rurales (`5`)**, con un **`80,0 %` (`36/45`)** concentrado en **`SRAR`** (*Asentamiento Rural*, `25`) y **`SRPA`** (*Protección Agraria*, `11`). Dado que el asentamiento rural existe para facilitar la residencia de pequeñas comunidades ligadas al trabajo agrícola, estas categorías deben vigilarse con especial cautela frente a su posible abuso como vía de implantación de *Casas Rurales* y *Viviendas Vacacionales*.
