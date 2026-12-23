import ee
import json
import time
import requests
import numpy as np
from PIL import Image

t0 = time.time()
ee.Initialize(project='gee-test-518516')

with open(r'c:\dev\QGIS-testing\gee_tenerife\centroids.json') as f:
    raw = json.load(f)
centroids = {int(k): v for k, v in raw.items()}

BBOX = [-16.94, 27.99, -16.11, 28.60]
tenerife = ee.Geometry.Rectangle(BBOX)
band_names = [f'A{i:02d}' for i in range(64)]

emb_col = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL').filterBounds(tenerife)
emb_2017 = emb_col.filterDate('2017-01-01', '2018-01-01').mosaic().select(band_names).toFloat()
emb_2025 = emb_col.filterDate('2025-01-01', '2026-01-01').mosaic().select(band_names).toFloat()

wc = ee.ImageCollection('ESA/WorldCover/v200').first().clip(tenerife)
land_mask = wc.neq(80)

def dot_vec(img, vec):
    c = ee.Image.constant(vec).rename(band_names).toFloat()
    return img.multiply(c).reduce(ee.Reducer.sum())

rural_classes = [10, 20, 30, 40, 60]

def urban_margin(img):
    sim_u = dot_vec(img, centroids[50])
    sim_r_max = ee.Image.cat([dot_vec(img, centroids[c]) for c in rural_classes]).reduce(ee.Reducer.max())
    return sim_u.subtract(sim_r_max)

margin_2017 = urban_margin(emb_2017).updateMask(land_mask)
margin_2025 = urban_margin(emb_2025).updateMask(land_mask)
emb_change = ee.Image(1).subtract(emb_2017.multiply(emb_2025).reduce(ee.Reducer.sum())).updateMask(land_mask)

existing_urban = margin_2017.gt(0.0).unmask(0)
rural_to_urban = margin_2017.lt(-0.02).And(margin_2025.gt(0.02)).And(emb_change.gt(0.10)).unmask(0)

# Encode: R = rural_to_urban, G = existing_urban, B = land_mask
mask_rgb = ee.Image.cat([
    rural_to_urban.multiply(255).uint8(),
    existing_urban.multiply(255).uint8(),
    land_mask.unmask(0).multiply(255).uint8()
])

# Request at 600x490 (~135 m/px island overview -> low memory, fast)
url_mask = mask_rgb.getThumbURL({
    'region': tenerife,
    'dimensions': '600x490',
    'format': 'png',
    'crs': 'EPSG:4326',
    'min': 0,
    'max': 255
})
print(f'Requesting mask PNG ({time.time() - t0:.1f}s)...')
r = requests.get(url_mask, timeout=120)
if r.status_code != 200:
    print('ERROR:', r.status_code, r.text[:500])
    raise SystemExit(1)
with open(r'c:\dev\QGIS-testing\gee_tenerife\island_mask.png', 'wb') as f:
    f.write(r.content)
print(f'Saved island_mask.png ({time.time() - t0:.1f}s)')

# Fetch Sentinel-2 2025 cloud-free basemap at 1000x820 (3 bands -> ultra fast!)
s2_2025 = (
    ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(tenerife)
    .filterDate('2025-01-01', '2025-12-31')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
    .median()
    .clip(tenerife)
)
url_s2 = s2_2025.getThumbURL({
    'bands': ['B4', 'B3', 'B2'],
    'min': 200,
    'max': 2600,
    'gamma': 1.2,
    'region': tenerife,
    'dimensions': '1000x820',
    'format': 'png',
    'crs': 'EPSG:4326'
})
print(f'Requesting Sentinel-2 2025 basemap ({time.time() - t0:.1f}s)...')
r2 = requests.get(url_s2, timeout=120)
r2.raise_for_status()
with open(r'c:\dev\QGIS-testing\gee_tenerife\island_s2_2025.png', 'wb') as f:
    f.write(r2.content)
print(f'Saved island_s2_2025.png ({time.time() - t0:.1f}s)')

# Compute stats & hotspots locally in NumPy
arr = np.array(Image.open(r'c:\dev\QGIS-testing\gee_tenerife\island_mask.png').convert('RGB'))
H, W, _ = arr.shape
exp = (arr[:, :, 0] > 127)
urb17 = (arr[:, :, 1] > 127)
land = (arr[:, :, 2] > 127)

lon_span = BBOX[2] - BBOX[0]
lat_span = BBOX[3] - BBOX[1]
km_per_deg_lat = 110.82
km_per_deg_lon = 111.32 * np.cos(np.deg2rad(28.3))
px_area_ha = (lon_span * km_per_deg_lon / W) * (lat_span * km_per_deg_lat / H) * 100.0

print(f'Image shape: {W}x{H}, px_area_ha: {px_area_ha:.4f}')
print(f'Land area: {land.sum() * px_area_ha:.1f} ha ({land.sum() * px_area_ha / 100:.1f} km2)')
print(f'Urban 2017: {urb17.sum() * px_area_ha:.1f} ha ({urb17.sum() * px_area_ha / 100:.2f} km2)')
print(f'Rural -> Urban Expansion (2017-2025): {exp.sum() * px_area_ha:.1f} ha ({exp.sum() * px_area_ha / 100:.2f} km2)')
print(f'Relative Urban Growth: {100.0 * exp.sum() / max(urb17.sum(), 1):.1f}%')

# Find top non-overlapping ~3.5 km expansion hotspots
win = 24
exp_f = exp.astype(float)
cs = np.pad(exp_f, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
box_sum = cs[win:, win:] - cs[:-win, win:] - cs[win:, :-win] + cs[:-win, :-win]

hotspots = []
bs = box_sum.copy()
for k in range(6):
    idx = np.unravel_index(np.argmax(bs), bs.shape)
    val = bs[idx]
    if val < 3:
        break
    cy = idx[0] + win / 2.0
    cx = idx[1] + win / 2.0
    lon = BBOX[0] + (cx / W) * lon_span
    lat = BBOX[3] - (cy / H) * lat_span
    hotspots.append({
        'rank': k + 1,
        'lon': round(float(lon), 4),
        'lat': round(float(lat), 4),
        'exp_ha': round(float(val * px_area_ha), 1)
    })
    y0, y1 = max(0, idx[0] - win), min(bs.shape[0], idx[0] + win)
    x0, x1 = max(0, idx[1] - win), min(bs.shape[1], idx[1] + win)
    bs[y0:y1, x0:x1] = 0

print('=== TOP HOTSPOTS ===')
print(json.dumps(hotspots, indent=2))

with open(r'c:\dev\QGIS-testing\gee_tenerife\island_summary.json', 'w') as f:
    json.dump({
        'bbox': BBOX,
        'land_km2': round(float(land.sum() * px_area_ha / 100), 1),
        'urban_2017_km2': round(float(urb17.sum() * px_area_ha / 100), 2),
        'expansion_ha': round(float(exp.sum() * px_area_ha), 1),
        'expansion_km2': round(float(exp.sum() * px_area_ha / 100), 2),
        'growth_pct': round(float(100.0 * exp.sum() / max(urb17.sum(), 1)), 1),
        'hotspots': hotspots
    }, f, indent=2)
