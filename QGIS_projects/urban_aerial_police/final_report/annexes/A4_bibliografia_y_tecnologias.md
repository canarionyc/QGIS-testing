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
5. **Ley 13/2015, de 24 de junio**, de Reforma de la Ley Hipotecaria y del Texto Refundido de la Ley de Catastro Inmobiliario (coordinación gráfica obligatoria mediante GML para segregaciones, reparcelaciones e inmatriculaciones).
6. **Ley 4/2017, de 13 de julio, del Suelo y de los Espacios Naturales Protegidos de Canarias** (y **Decreto 183/2018**, Reglamento de Gestión y Ejecución del Planeamiento). Marco vigente de clasificación del Suelo Rústico (`SR*`), usos admisibles, parcelaciones urbanísticas (Arts. 79–80) y disciplina urbanística.
7. **Real Decreto 390/2021, de 1 de junio**, por el que se aprueba el procedimiento básico para la certificación de la eficiencia energética de los edificios (obligatoriedad de CEE inscrito en el registro autonómico para viviendas en venta o alquiler).
8. **Sentencia del Tribunal Superior de Justicia de Canarias (TSJC) de 25 de abril de 2014**, por la que se anula el PGO de Arona de 2011 y recobra vigencia el PGO de Arona de 1994.

## A4.2 Fuentes de datos oficiales y portales públicos

- **Dirección General del Catastro (Ministerio de Hacienda):** Descarga masiva INSPIRE (`CadastralParcel` y `Building` / `BuildingPart` en GML) y servicio web oficial `OVC Consulta_DNPRC` (`sedecatastro.gob.es`).
- **GRAFCAN / IDECanarias / SITCAN:** Ortofoto oficial de Tenerife a `12,5 cm/píxel` (`OrtoExpress`), Callejero WMS, Red Canaria de Espacios Naturales Protegidos (`eennpp.shp`) y planeamiento municipal homogeneizado SIPU (`CLA.shp`, `opendata.sitcan.es`).
- **Portal de Datos Abiertos del Gobierno de Canarias (`datos.canarias.es`):**
  - *Establecimientos extrahoteleros de tipología vivienda vacacional inscritos en el Registro General Turístico de Canarias* (`30.416` filas en Tenerife).
  - *Establecimientos extrahoteleros sin viviendas vacacionales* (`2.798` filas en Canarias).
  - *Establecimientos hoteleros inscritos en el Registro General Turístico* (`850` filas en Canarias).
  - *Certificados de eficiencia energética de edificios de Canarias* (`rcee.csv`, `402.363` expedientes; `166.869` en Tenerife).
- **Google Maps Platform:** *Places API (New)* (`searchNearby`), *Street View Static API* (imágenes exteriores de 2024–2026) y *Maps Static API*.
- **Google Earth Engine, NOAA & AWS:** `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG` (radiancia nocturna mensual 2015–2025, mediana anual, ~`460 m`) y elevación AWS Terrarium (`z=14`) para vistas topográficas 3D.

## A4.3 Referencias técnicas y modelos de Inteligencia Artificial

- **Elvidge, C. D. et al. (2017/2021):** *VIIRS night-time lights* (Earth Observation Group / NOAA; producto `VCMSLCFG` corregido de luz parásita).
- **Oquab, M. et al. (2023/2024):** *DINOv2: Learning Robust Visual Features without Supervision* (Meta AI; variante `dinov2-with-registers-large`).
- **Ravi, N. et al. (2024):** *SAM 2: Segment Anything in Images and Videos* (Meta AI; variante `SAM 2.1` para delineación de cubiertas no catastradas).
- **Google DeepMind (2025/2026):** Familia multimodal **Gemini** (`gemini-3.5-flash-lite` para clasificación visual de tarjetas duales en Fase 3, frente a línea base local `Qwen2.5-VL-7B-Instruct`).

## A4.4 Stack tecnológico y reproducibilidad

| Capa | Herramientas y versiones utilizadas |
| :--- | :--- |
| **SIG y visualización** | QGIS Desktop `3.44.8` LTR (PyQGIS), GeoPackage (`GPKG`), GDAL/OGR `3.12.3` (`ogr2ogr`, `gdalbuildvrt`), PROJ (`EPSG:4083` / `EPSG:32628`) |
| **Base de datos espacial** | PostgreSQL `18` + PostGIS `3.6` (`urban_aerial_police.tenerife_coast`, índices `GIST`, 12 tablas y 4 vistas SQL) |
| **Python y geoprocesamiento** | Python `3.12`, GeoPandas, Shapely, Rasterio, NumPy, SciPy, Pandas, Pillow, PyVista (modelos 3D topográficos) |
| **IA y teledetección** | Google Earth Engine (NOAA VIIRS), PyTorch, DINOv2, SAM 2.1, Gemini API, OpenCV/HSV (escáner de piscinas) |
| **Maquetación y entrega** | Markdown modular con preprocesador `{{include: ...}}` (`final_report/build_final_report.py`), **Pandoc 3.7 + XeLaTeX** (`Latin Modern Roman` + `microtype` + gráficos vectoriales) y portal web GitHub Pages |
