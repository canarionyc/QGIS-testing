# Capítulo 2 — Metodología de Doble Flujo (Directo e Inverso)

La experiencia del piloto de **El Fraile (Arona)** demostró que el barrido aéreo clásico no detecta viviendas ya catastradas sin piscina, mientras que el rastreo turístico no detecta villas privadas no alquiladas. Por ello, el sistema fusiona **dos flujos complementarios** sobre `EPSG:4083` (`REGCAN95 / UTM 28N`), integrados en **PostGIS** y **QGIS**.

![Diagrama de flujo del doble pipeline Directo e Inverso](../figures/fig_workflow_dual.svg)
*Figura 2.1: Arquitectura completa de doble flujo (generada con Graphviz) integrando detección aérea (DINOv2 + SAM 2.1 + HSV + VLM), auditoría turística inversa (VV + no-VV + Google Maps Places), cruce oficial CEE (402.363 registros) y control de calidad visual.*

## 2.1 Claves operativas de cada rama

- **Rama Directa (Fases 0, 0b, 2 y 3):** Cruza planeamiento municipal (`CLA.shp`, PGO Arona 1994 tras la sentencia TSJC de 2014) con Catastro INSPIRE, escanea piscinas azules en espacio **HSV** alrededor de fincas agrarias (`25 m`), segmenta obra sin catastrar con **DINOv2 + SAM 2.1** sobre ortofoto GRAFCAN (`12,5 cm/px`) y audita las `44` detecciones ENP con **Gemini VLM** (tarjetas duales `896×448 px`, umbral habitabilidad `25 m²`, *Decreto 117/2006*).
- **Rama Inversa (Turismo → Territorio y CEE):** Cubre el **100 %** de cada uno de los `18` EENNPP costeros más franja de `50 m` en `SR*` mediante `96` círculos deduplicados (`200 m`), fusiona `30.416` VV + `662` alojamientos no-VV + *Google Maps Places API (New)*, consulta Catastro OVC (`Consulta_DNPRC` + división horizontal `lrcdnp`), verifica el **Registro Oficial de CEE de Canarias** (`rcee_canarias.csv`) y exige **control visual directo** (Street View y ortofoto) para eliminar falsos positivos.
