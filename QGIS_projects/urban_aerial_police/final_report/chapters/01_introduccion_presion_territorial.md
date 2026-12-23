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

![Expansión rural a urbana en Tenerife 2017–2025](../../../../gee_tenerife/tenerife_urban_expansion_2017_2025.png)
*Figura 1.1: Expansión edificada de alta confianza en Tenerife entre 2017 y 2025 (+245 ha) mediante embeddings satelitales 64-D a 10 m en Google Earth Engine.*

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

![Mapa diagnóstico en El Fraile: Catastro sobre Suelo Rústico y Ortofoto](../../PoC_Arona_ElFraile_Catastro_SR.png)
*Figura 1.2: Piloto diagnóstico en El Fraile (Arona) mostrando edificaciones consolidadas sobre `SRPA-1` (A), invasión de banda viaria `SRPI` (B) y núcleos sin cartografiar en Catastro (C).*

## 1.3 Ámbito del proyecto

El estudio cubre **12 municipios costeros** (El Rosario a Santiago del Teide; `263,4 km²`, `208,3 km²` de Suelo Rústico) y el **100 % de los 18 Espacios Naturales Protegidos** del corredor. Todo el material y los dosieres individuales se publican en [structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura).
