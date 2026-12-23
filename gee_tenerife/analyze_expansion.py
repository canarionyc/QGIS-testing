import ee
import json
import math
import time

t0 = time.time()
ee.Initialize(project='gee-test-518516')

tenerife = ee.Geometry.Rectangle([-16.95, 27.98, -16.10, 28.60])

emb_col = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL').filterBounds(tenerife)
emb_2017 = emb_col.filterDate('2017-01-01', '2018-01-01').mosaic().clip(tenerife)
emb_2021 = emb_col.filterDate('2021-01-01', '2022-01-01').mosaic().clip(tenerife)
emb_2025 = emb_col.filterDate('2025-01-01', '2026-01-01').mosaic().clip(tenerife)

band_names = [f'A{i:02d}' for i in range(64)]

# ESA WorldCover 2021 (10 m): 10=Trees, 20=Shrub, 30=Grass, 40=Crops, 50=Built-up, 60=Bare/Volcanic, 80=Water
wc = ee.ImageCollection('ESA/WorldCover/v200').first().clip(tenerife).rename('lc')
land_mask = wc.neq(80)

# Step 1: Compute 64-D class centroids over Tenerife in ONE grouped reduceRegion call (at 50 m scale -> instant!)
grouped = emb_2021.select(band_names).addBands(wc).updateMask(land_mask).reduceRegion(
    reducer=ee.Reducer.mean().repeat(64).group(groupField=64, groupName='lc'),
    geometry=tenerife,
    scale=100,
    maxPixels=1e9,
    bestEffort=True
).getInfo()

print(f'Centroids computed in {time.time() - t0:.1f}s')

centroids = {}
for g in grouped['groups']:
    lc = g['lc']
    vec = g['mean']
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        centroids[lc] = [v / norm for v in vec]

print('Classes found:', sorted(centroids.keys()))

# Save centroids for reuse in rendering script & Code Editor snippet
with open(r'c:\dev\QGIS-testing\gee_tenerife\centroids.json', 'w') as f:
    json.dump(centroids, f, indent=2)

def cos_sim_to_vec(img, vec):
    vec_img = ee.Image.constant(vec).rename(band_names)
    return img.select(band_names).multiply(vec_img).reduce(ee.Reducer.sum())

rural_classes = [c for c in [10, 20, 30, 40, 60] if c in centroids]

def urban_margin(img):
    sim_u = cos_sim_to_vec(img, centroids[50])
    rural_sims = ee.Image.cat([cos_sim_to_vec(img, centroids[c]) for c in rural_classes])
    sim_r_max = rural_sims.reduce(ee.Reducer.max())
    return sim_u.subtract(sim_r_max)

margin_2017 = urban_margin(emb_2017).updateMask(land_mask)
margin_2025 = urban_margin(emb_2025).updateMask(land_mask)

# Cosine distance between 2017 and 2025 across all 64 dimensions
emb_change = ee.Image(1).subtract(
    emb_2017.select(band_names).multiply(emb_2025.select(band_names)).reduce(ee.Reducer.sum())
).updateMask(land_mask)

# Existing urban (2017) & Rural -> Urban expansion (2017 -> 2025)
existing_urban = margin_2017.gt(0.0)
rural_to_urban = margin_2017.lt(-0.02).And(margin_2025.gt(0.02)).And(emb_change.gt(0.12))

pixel_area_ha = ee.Image.pixelArea().divide(10000.0)
stats_img = ee.Image.cat([
    land_mask.multiply(pixel_area_ha).rename('land_ha'),
    existing_urban.multiply(pixel_area_ha).rename('urban_2017_ha'),
    rural_to_urban.multiply(pixel_area_ha).rename('expansion_ha'),
    margin_2025.gt(0.0).multiply(pixel_area_ha).rename('urban_2025_ha')
])

# Compute island + all subregions in ONE reduceRegions call!
zones_fc = ee.FeatureCollection([
    ee.Feature(tenerife, {'zone': 'ALL_TENERIFE'}),
    ee.Feature(ee.Geometry.Rectangle([-16.80, 27.99, -16.56, 28.18]), {'zone': 'South Coast (Adeje-Arona-San Miguel)'}),
    ee.Feature(ee.Geometry.Rectangle([-16.56, 28.00, -16.44, 28.16]), {'zone': 'Granadilla-San Isidro-El Medano'}),
    ee.Feature(ee.Geometry.Rectangle([-16.40, 28.40, -16.20, 28.53]), {'zone': 'Metro (Santa Cruz-La Laguna-El Rosario)'}),
    ee.Feature(ee.Geometry.Rectangle([-16.48, 28.22, -16.32, 28.40]), {'zone': 'East (Guimar-Candelaria-Arafo)'}),
    ee.Feature(ee.Geometry.Rectangle([-16.65, 28.35, -16.38, 28.54]), {'zone': 'North (Orotava-Puerto-Tacoronte)'}),
    ee.Feature(ee.Geometry.Rectangle([-16.88, 28.16, -16.70, 28.33]), {'zone': 'West (Guia de Isora-Santiago del Teide)'}),
])

zone_stats = stats_img.reduceRegions(
    collection=zones_fc,
    reducer=ee.Reducer.sum(),
    scale=20
).getInfo()

print(f'Zone stats computed in {time.time() - t0:.1f}s')
summary = {}
for f in zone_stats['features']:
    p = f['properties']
    z = p['zone']
    summary[z] = {
        'land_ha': round(p.get('land_ha', 0), 1),
        'urban_2017_ha': round(p.get('urban_2017_ha', 0), 1),
        'urban_2025_ha': round(p.get('urban_2025_ha', 0), 1),
        'expansion_ha': round(p.get('expansion_ha', 0), 1),
    }
print(json.dumps(summary, indent=2))

# Find top expansion hotspot cells (1 km grid via reduceResolution / sample at 1 km)
density = rural_to_urban.focalMean(radius=500, units='meters').rename('density')
pts = density.sample(region=tenerife, scale=1500, geometries=True).sort('density', False).limit(10).getInfo()
print(f'Hotspots computed in {time.time() - t0:.1f}s')
hotspots = []
for f in pts['features']:
    c = f['geometry']['coordinates']
    d = f['properties']['density']
    hotspots.append({'lon': round(c[0], 4), 'lat': round(c[1], 4), 'density': round(d, 4)})
    print(f"  lon={c[0]:.4f}, lat={c[1]:.4f}, density={d:.4f}")

with open(r'c:\dev\QGIS-testing\gee_tenerife\stats.json', 'w') as f:
    json.dump({'summary': summary, 'hotspots': hotspots}, f, indent=2)
