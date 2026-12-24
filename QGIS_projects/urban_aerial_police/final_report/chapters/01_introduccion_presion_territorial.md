# Capítulo 1 — Introducción: Presión Territorial y Ámbito del Corredor Costero

## 1.1 Crecimiento asimétrico en Tenerife: luces nocturnas NOAA VIIRS (2015–2025)

En una isla de relieve abrupto y superficie estrictamente finita (`2.024,6 km²`), donde casi la mitad del territorio goza de alguna figura de protección ambiental, el crecimiento sostenido de la población residente y de la actividad turística no se absorbe únicamente mediante la densificación de los núcleos urbanos consolidados (`SUC`). Cuando el suelo urbano y urbanizable disponible se satura o se encarece, la presión residencial y alojativa tiende a **desbordarse hacia el Suelo Rústico (`SR*`)** —históricamente agrario o de protección territorial— y hacia los bordes e interior de los **Espacios Naturales Protegidos (`EENNPP`)**.

Para cuantificar esta dinámica a escala insular sin las confusiones ópticas que generan los invernaderos de platanera y las cubiertas agrícolas en clasificadores satelitales convencionales, se analizó la serie multitemporal de **radiancia nocturna NOAA VIIRS DNB** en **Google Earth Engine** (`NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`, mediana anual de 12 meses a ~`460 m`, **2015–2025**). Dado que los invernaderos agrícolas y las plantas fotovoltaicas permanecen apagados de noche, la luz nocturna mide de forma directa la **huella urbana y turística activa**, mientras que las zonas en descenso reflejan el apantallamiento LED promovido por la *Ley del Cielo*:

| Zona analizada en Tenerife (mediana anual VIIRS) | Radiancia 2015 *(nW/cm²/sr)* | Radiancia 2025 *(nW/cm²/sr)* | Variación 2015–2025 |
| :--- | ---: | ---: | ---: |
| **Granadilla / San Isidro / Puerto de Granadilla** | 3.343,2 | 4.245,7 | **+27,0 %** |
| **Costa Adeje / El Madroñal** | 3.732,3 | 4.112,8 | **+10,2 %** |
| **Arona / Las Chafiras / Los Cristianos** | 4.767,4 | 4.966,6 | **+4,2 %** |
| **Total Sur de Tenerife** | **15.208,6** | **17.025,5** | **+11,9 %** |
| **Área Metropolitana Norte (Santa Cruz–La Laguna)** | 17.613,9 | 14.309,5 | **−18,8 %** |
| **Conjunto insular (Tenerife completo)** | 44.403,1 | 42.802,1 | **−3,6 %** |

El resultado revela un **vuelco territorial claro**: mientras el conjunto de la isla redujo su emisión nocturna un `−3,6 %` y el Área Metropolitana Norte bajó un `−18,8 %` gracias al apantallamiento lumínico y a un tejido urbano ya consolidado, el **Sur de Tenerife creció un `+11,9 %` y superó en radiancia total al Norte**, liderado por el eje Granadilla–San Isidro (`+27,0 %`) y Costa Adeje (`+10,2 %`).

![Evolución de la radiancia nocturna NOAA VIIRS en Tenerife 2015–2025](../figures/fig_viirs_trend_es.svg)
*Figura 1.1: Evolución del índice de radiancia nocturna (2015 = 100) en las principales zonas de Tenerife entre 2015 y 2025 (NOAA VIIRS DNB). Tras el bache turístico de 2020–2021, el Sur de Tenerife supera al Área Metropolitana Norte.*

<!-- pagebreak -->

![Mapa de radiancia nocturna y cambio 2015–2025 en el Sur de Tenerife](../../../../gee-testing/viirs_nightlights/south_tenerife_viirs_2015_2025_map.png)
*Figura 1.2: Huella nocturna en 2025 (arriba) y cambio neto de radiancia 2015–2025 (abajo) en el Sur de Tenerife (NOAA VIIRS DNB, ~460 m). Tonos cálidos: expansión urbana y turística activa; tonos azules: reducción lumínica por apantallamiento LED (Ley del Cielo). Los invernaderos agrícolas permanecen oscuros.*

<!-- pagebreak -->

## 1.2 Del fenómeno macro al problema de disciplina urbanística

El crecimiento difuso sobre el suelo rústico adopta tres formas difíciles de vigilar únicamente con inspecciones tradicionales sobre el terreno:

1. **Edificaciones y ampliaciones no cartografiadas:** construcciones nuevas o alas adosadas sin huella en Catastro.
2. **Viviendas encubiertas bajo uso agrario:** fincas declaradas fiscalmente como almacenes o cuartos de aperos que ocultan chalets y piscinas recreativas.
3. **Explotación turística sin control en suelos protegidos:** viviendas anunciadas online en `EENNPP` o su borde rústico sin registro de Vivienda Vacacional (`VV`) ni Certificado de Eficiencia Energética (`CEE`).

## 1.3 Ámbito territorial del corredor costero

Para descender de la escala satelital a la inspección parcelaria de alta resolución (`12,5 cm/píxel`), el estudio cubre **12 municipios costeros** del Sur y Oeste de Tenerife —desde **El Rosario (Radazul)** hasta **Santiago del Teide (Acantilado de Los Gigantes)**— en una franja de `2,5 km` hacia el interior (`263,4 km²` totales, de los cuales `208,3 km²` son Suelo Rústico `SR*`), junto con el **100 % de los 18 Espacios Naturales Protegidos** del corredor. Todo el material cartográfico y los dosieres individuales se publican en [structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura](https://structuredguy.github.io/Canary-Islands-Land-Classification/Tareas/Trabajo_Fin_Asignatura).

![Mapa general del Corredor Costero Sur y Oeste, 18 EENNPP y 10 casos verificados](../figures/fig_corridor_overview_map.svg)
*Figura 1.3: Ámbito territorial del estudio en Tenerife (EPSG:4083): franja costera de 2,5 km en los 12 municipios analizados, los 18 Espacios Naturales Protegidos auditados, el piloto diagnóstico de El Fraile (Arona) y la localización de los 10 casos verificados (8 con alertas y sin CEE; 2 conformes con CEE vigente).*
