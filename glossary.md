# GIS-Testing Workspace Glossary

Shared alphabetical reference of remote-sensing, GIS, Earth-observation, and urban-planning acronyms used across `c:\dev\QGIS-testing`.

| Acronym | Full Name | Meaning / Context |
| :--- | :--- | :--- |
| **ANBH** | Average Net Building Height | Mean building height (m) within built-up pixels (`GHS_BUILT_H`). |
| **AOI** | Area of Interest | Bounding box or polygon defining the spatial extent of an analysis or dataset. |
| **BOA** | Bottom of Atmosphere | Surface reflectance after atmospheric correction (e.g., Sentinel-2 L2A). |
| **CLMS** | Copernicus Land Monitoring Service | EU Earth-observation land products (Urban Atlas, HRL Imperviousness, CORINE). |
| **COG** | Cloud Optimized GeoTIFF | Tiled GeoTIFF structured for HTTP range-request streaming (used by Planetary Computer / QGIS). |
| **CRS** | Coordinate Reference System | Spatial reference definition (e.g., `EPSG:4326` WGS84, `EPSG:32628` UTM 28N for Canary Islands). |
| **DEGURBA** | Degree of Urbanisation | Official Eurostat/JRC/UN settlement classification (Urban Centre, Urban Cluster, Rural) in `GHS_SMOD`. |
| **DEM / DSM / DTM** | Digital Elevation / Surface / Terrain Model | Elevation grids: DSM includes buildings/trees, DTM is bare ground (`nDSM = DSM - DTM` gives object heights). |
| **DN** | Digital Number | Raw integer pixel value prior to physical radiometric scaling (e.g., Sentinel-2 `+1000` offset since 2022). |
| **EEA** | European Environment Agency | EU agency overseeing Copernicus Urban Atlas and land-uptake/sprawl indicators. |
| **ENP / EENNPP** | Espacio(s) Natural(es) Protegido(s) | Legally protected natural areas in the Canary Islands (*Ley 12/1994*; 43 in Tenerife, 18 audited coastal ENPs). |
| **EPSG** | European Petroleum Survey Group | Standard registry of numeric CRS codes (e.g., `EPSG:32628`). |
| **FUA** | Functional Urban Area | Core city plus commuting zone (mapping unit of Copernicus Urban Atlas). |
| **GEE** | Google Earth Engine | Cloud geospatial platform for server-side planetary-scale raster/vector processing. |
| **GHSL** | Global Human Settlement Layer | European Commission JRC suite of global built-up, morphology, height, settlement, and population grids (`P2023A`). |
| **GHS_BUILT_C** | GHSL Built-Up Characteristics | 10 m morphological/functional grid separating Residential vs. Non-Residential buildings by height class. |
| **GHS_BUILT_H** | GHSL Built-Up Height | 100 m Average Net Building Height (m) grid. |
| **GHS_BUILT_S** | GHSL Built-Up Surface | 100 m total and non-residential (`built_surface_nres`) building footprint area (m²), 1975–2030. |
| **GHS_POP** | GHSL Population Grid | 100 m residential population counts per cell, 1975–2030. |
| **GHS_SMOD** | GHSL Settlement Model | 1 km DEGURBA settlement-tier grid (Urban Centre `30` down to Rural `11–12`), 1975–2030. |
| **GPKG** | GeoPackage | Open SQLite-based geospatial container format for vector and raster layers (standard in QGIS). |
| **GRAFCAN** | Cartográfica de Canarias | Official Canary Islands regional mapping & orthoimagery agency. |
| **GRD** | Ground Range Detected | Sentinel-1 SAR product projected to ground range, not radiometrically terrain-corrected. |
| **HREA** | High Resolution Electricity Access | Settlement-level nighttime-lights electrification dataset on Planetary Computer. |
| **HRL** | High Resolution Layers | Copernicus 10 m thematic rasters (e.g., Imperviousness, Tree Cover Density). |
| **IW** | Interferometric Wide Swath | Default Sentinel-1 land acquisition mode (~250 km swath, ~20 × 22 m native resolution). |
| **JRC** | Joint Research Centre | European Commission's science and knowledge service (producer of GHSL). |
| **L2A** | Level-2A | Sentinel-2 atmospherically corrected bottom-of-atmosphere (BOA) surface reflectance product. |
| **LULC** | Land Use / Land Cover | Categorical surface classification (built-up, crops, trees, rangeland, water, etc.). |
| **MPC** | Microsoft Planetary Computer | Open STAC + COG/Zarr geospatial data catalog hosted on Azure Blob Storage. |
| **NDBI** | Normalized Difference Built-up Index | `(SWIR1 - NIR) / (SWIR1 + NIR)` = `(B11 - B08) / (B11 + B08)`; higher on concrete/bare soil, negative on cropped greenhouses. |
| **nDSM** | Normalized Digital Surface Model | `DSM - DTM`; isolates above-ground height of buildings and trees. |
| **NDVI** | Normalized Difference Vegetation Index | `(NIR - Red) / (NIR + Red)` = `(B08 - B04) / (B08 + B04)`; measures green vegetation vigor. |
| **NIR** | Near-Infrared | Spectral band ~780–900 nm (Sentinel-2 `B08`); strongly reflected by healthy plant foliage. |
| **PGI** | Plastic Greenhouse Index | Sentinel-2 index (`100 * B02 * (B08 - B04) / (1 - (B02 + B03 + B08)/3)`) separating plastic greenhouses from concrete/soil. *(Sometimes informally misread as PCI.)* |
| **RPGI** | Retrogressive Plastic Greenhouse Index | Simplified plastic-roof index (`B02 / (1 - (B02 + B03 + B08)/3)`) capturing fallow/bright white plastic roofs. |
| **RTC** | Radiometrically Terrain Corrected | Terrain-flattened and geocoded SAR imagery (`sentinel-1-rtc`), removing slope-induced brightness distortion. |
| **SAR** | Synthetic Aperture Radar | Active microwave radar imaging (e.g., Sentinel-1 C-band); sees through clouds day and night. |
| **SIOSE** | Sistema de Información sobre Ocupación del Suelo de España | Official Spanish high-resolution land-use/land-cover vector database (IGN). |
| **STAC** | SpatioTemporal Asset Catalog | Open JSON/REST specification for indexing and searching cloud geospatial imagery. |
| **SWIR** | Short-Wave Infrared | Spectral bands ~1.6 µm (`B11`, SWIR-1) and ~2.2 µm (`B12`, SWIR-2); sensitive to moisture, minerals, and plastics. |
| **URI / WUI** | Urban–Rural / Wildland–Urban Interface | Transition belt where urban structures meet rural or vegetated land. |
| **UTM** | Universal Transverse Mercator | Projected metric coordinate system (Tenerife lies in Zone 28N, `EPSG:32628`). |
| **VIIRS** | Visible Infrared Imaging Radiometer Suite | Satellite sensor providing global monthly nighttime lights (`DNB`). |
| **VRT** | Virtual Raster (GDAL) | XML mosaic file referencing multiple GeoTIFF tiles on disk as one seamless raster without duplicating data. |
| **VV / VH** | Vertical–Vertical / Vertical–Horizontal | Radar polarizations: `VV` (co-pol) highlights surface/double-bounce walls; `VH` (cross-pol) highlights volume scattering (foliage/wire grids). |
| **WMS** | Web Map Service | OGC standard streaming rendered map tiles (e.g., GRAFCAN `OrtoExpress` orthophotos) on demand over HTTP. |
