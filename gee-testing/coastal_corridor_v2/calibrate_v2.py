import ee
import json
import math
import time

t0 = time.time()
ee.Initialize(project='gee-test-518516')

# Print the 12 coastal corridor municipalities
d = json.load(open(r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2\coastal_zones_4326.geojson', encoding='utf-8'))
print('=== 12 COASTAL CORRIDOR MUNICIPALITIES (2.5 km band) ===')
for i, f in enumerate(d['features'], 1):
    print(f"  {i:2d}. {f['properties']['municipio']:25s} ({f['properties']['coastal_km2']:.2f} km2)")

band_names = [f'A{i:02d}' for i in range(64)]
emb_2025 = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL').filterDate('2025-01-01', '2026-01-01').mosaic().select(band_names).toFloat()
emb_2017 = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL').filterDate('2017-01-01', '2018-01-01').mosaic().select(band_names).toFloat()

# Sentinel-1 IW VV & VH (annual median in dB) for 2017 and 2025
def get_s1(year):
    return (
        ee.ImageCollection('COPERNICUS/S1_GRD')
        .filterDate(f'{year}-01-01', f'{year+1}-01-01')
        .filter(ee.Filter.eq('instrumentMode', 'IW'))
        .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
        .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
        .select(['VV', 'VH'])
        .median()
    )

s1_17 = get_s1(2017)
s1_25 = get_s1(2025)

# Sentinel-2 median NDVI & NDBI for 2017 & 2025
def get_s2_indices(year):
    col = (
        ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
        .filterDate(f'{year}-01-01', f'{year+1}-01-01')
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
        .median()
    )
    ndvi = col.normalizedDifference(['B8', 'B4']).rename('ndvi')
    ndbi = col.normalizedDifference(['B11', 'B8']).rename('ndbi')
    # Plastic Greenhouse Indicator: bright Blue+Green vs SWIR
    b2 = col.select('B2').divide(10000.0)
    b11 = col.select('B11').divide(10000.0)
    pghi = b2.subtract(b11).divide(b2.add(b11).add(1e-4)).rename('pghi')
    return ee.Image.cat([ndvi, ndbi, pghi])

s2_17 = get_s2_indices(2017)
s2_25 = get_s2_indices(2025)

# Reference sample regions in South Tenerife (verified directly from our Sentinel-2 imagery & GRAFCAN):
# 1. Dense pure Urban Residential/Commercial (Playa de las Americas, Los Cristianos, San Isidro core, Adeje town)
urban_pure = ee.Geometry.MultiPolygon([
    [[[-16.731, 28.055], [-16.720, 28.055], [-16.720, 28.065], [-16.731, 28.065]]],  # Playa de las Americas
    [[[-16.718, 28.050], [-16.709, 28.050], [-16.709, 28.057], [-16.718, 28.057]]],  # Los Cristianos
    [[[-16.562, 28.072], [-16.552, 28.072], [-16.552, 28.080], [-16.562, 28.080]]],  # San Isidro urban core
    [[[-16.733, 28.118], [-16.723, 28.118], [-16.723, 28.126], [-16.733, 28.126]]],  # Adeje town
    [[[-16.373, 28.352], [-16.365, 28.352], [-16.365, 28.360], [-16.373, 28.360]]],  # Candelaria urban
])

# 2. Pure Plastic Greenhouses (Arona Guaza/Las Galletas greenhouse sea, Guia de Isora Playa San Juan/Alcala greenhouses)
greenhouse_pure = ee.Geometry.MultiPolygon([
    [[[-16.654, 28.031], [-16.643, 28.031], [-16.643, 28.040], [-16.654, 28.040]]],  # Guaza-Las Galletas greenhouses
    [[[-16.666, 28.026], [-16.657, 28.026], [-16.657, 28.034], [-16.666, 28.034]]],  # El Fraile-Guaza greenhouses
    [[[-16.798, 28.180], [-16.788, 28.180], [-16.788, 28.190], [-16.798, 28.190]]],  # Playa San Juan banana greenhouses
    [[[-16.826, 28.208], [-16.817, 28.208], [-16.817, 28.216], [-16.826, 28.216]]],  # Alcala greenhouses
])

# 3. Pure Photovoltaic Solar Parks (San Isidro south of TF-1 + Poligono Granadilla solar arrays)
solar_pure = ee.Geometry.MultiPolygon([
    [[[-16.559, 28.065], [-16.551, 28.065], [-16.551, 28.069], [-16.559, 28.069]]],  # San Isidro new solar park (saw in Panel A!)
    [[[-16.520, 28.095], [-16.512, 28.095], [-16.512, 28.101], [-16.520, 28.101]]],  # Poligono Granadilla solar
    [[[-16.495, 28.120], [-16.489, 28.120], [-16.489, 28.126], [-16.495, 28.126]]],  # Granadilla solar east
])

# 4. Irrigated Parks / Orchards / Golf Courses (Las Americas Golf, Costa Adeje Golf, Arona green zones)
park_orchard_pure = ee.Geometry.MultiPolygon([
    [[[-16.726, 28.059], [-16.718, 28.059], [-16.718, 28.065], [-16.726, 28.065]]],  # Golf Las Americas
    [[[-16.752, 28.103], [-16.743, 28.103], [-16.743, 28.110], [-16.752, 28.110]]],  # Golf Costa Adeje
    [[[-16.618, 28.027], [-16.609, 28.027], [-16.609, 28.034], [-16.618, 28.034]]],  # Golf del Sur
])

samples_fc = ee.FeatureCollection([
    ee.Feature(urban_pure, {'cls': 'urban_pure'}),
    ee.Feature(greenhouse_pure, {'cls': 'greenhouse'}),
    ee.Feature(solar_pure, {'cls': 'solar_park'}),
    ee.Feature(park_orchard_pure, {'cls': 'park_orchard'}),
])

# Compute mean 64-d embeddings + S1 VV/VH + S2 NDVI/NDBI/PGHI for each class in ONE call!
stack = emb_2025.addBands(s1_25).addBands(s2_25)
res = stack.reduceRegions(
    collection=samples_fc,
    reducer=ee.Reducer.mean(),
    scale=20
).getInfo()

print(f'\n=== EMPIRICAL SIGNATURE COMPARISON (2025, {time.time()-t0:.1f}s) ===')
v2_centroids = {}
# Start with existing natural centroids from v1 (10=Trees, 20=Shrub, 30=Grass, 40=Crops, 60=Bare/Volcanic)
with open(r'C:\dev\QGIS-testing\gee-testing\centroids.json') as f:
    v1_c = json.load(f)
for k in ['10', '20', '30', '40', '60']:
    v2_centroids[f'nat_{k}'] = v1_c[k]

for feat in res['features']:
    p = feat['properties']
    cname = p['cls']
    vec = [p[b] for b in band_names]
    norm = math.sqrt(sum(v * v for v in vec))
    v2_centroids[cname] = [v / norm for v in vec]
    print(f"  {cname:14s}: VV={p['VV']:+.2f} dB | VH={p['VH']:+.2f} dB | NDVI={p['ndvi']:+.3f} | NDBI={p['ndbi']:+.3f} | PGHI={p['pghi']:+.3f}")

with open(r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2\centroids_v2.json', 'w') as f:
    json.dump(v2_centroids, f, indent=2)
print('Saved centroids_v2.json!')
