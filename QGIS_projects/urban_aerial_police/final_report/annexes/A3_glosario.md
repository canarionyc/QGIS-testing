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
| **GEE** | **Google Earth Engine**. Plataforma en la nube para análisis satelital masivo empleada en el Capítulo 1 para procesar la serie de radiancia nocturna NOAA VIIRS (2015–2025) en Tenerife. |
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
| **VIIRS (DNB)** | *Visible Infrared Imaging Radiometer Suite — Day/Night Band* (NOAA). Sensor satelital de radiancia nocturna (~`460 m`) usado para medir la expansión urbana y turística activa evitando falsos positivos de invernaderos. |
| **VLM** | *Vision-Language Model* (modelo multimodal visión-lenguaje, como Gemini) capaz de examinar imágenes aéreas y razonar en texto si una detección es una vivienda, un almacén o un falso positivo. |
| **VRT** | *GDAL Virtual Raster*. Índice ligero que agrupa miles de teselas de ortofoto en un único mosaico virtual continuo sin duplicar archivos en disco. |
| **VV** | **Vivienda Vacacional**. Vivienda particular cedida temporalmente con fines turísticos bajo el *Decreto 113/2015* de Canarias. |

</div>
