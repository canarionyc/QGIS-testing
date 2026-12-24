import ee
import os
import time
import requests

t0 = time.time()
ee.Initialize(project='gee-test-518516')

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2'
CHIPS_DIR = os.path.join(OUT_DIR, '_before_2017')
os.makedirs(CHIPS_DIR, exist_ok=True)

# 6 verification windows (exact EPSG:32628 bounds matching the 12.5 cm GRAFCAN crops!)
sites = [
    ('adeje_p1',      328564.0, 3111939.0, 420),  # 840x840 m for 12.27 ha patch #1
    ('adeje_p2',      330665.0, 3106394.0, 280),  # 560x560 m for 2.94 ha patch #2
    ('adeje_p13',     324845.0, 3113405.0, 280),  # 560x560 m for patches #13 + #16
    ('granadilla_p3', 352380.0, 3106900.0, 300),  # 600x600 m for patches #3 + #26
    ('granadilla_p4', 346462.0, 3101750.0, 280),  # 560x560 m for 1.81 ha patch #4
    ('granadilla_p7', 348725.0, 3105886.0, 280),  # 560x560 m for 1.44 ha patch #7
]

s2_17 = (
    ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
    .filterDate('2017-01-01', '2017-12-31')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
    .median()
)

for sid, cx, cy, half in sites:
    reg = ee.Geometry.Rectangle([cx - half, cy - half, cx + half, cy + half], 'EPSG:32628', False)
    url = s2_17.getThumbURL({
        'bands': ['B4', 'B3', 'B2'],
        'min': 300, 'max': 2800, 'gamma': 1.2,
        'region': reg,
        'dimensions': '600x600',
        'format': 'png',
        'crs': 'EPSG:32628'
    })
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    out_p = os.path.join(CHIPS_DIR, f'{sid}_s2_2017.png')
    with open(out_p, 'wb') as f:
        f.write(r.content)
    print(f'Saved {sid}_s2_2017.png ({time.time()-t0:.1f}s)', flush=True)

# Also fetch crisp Sentinel-2 2025 basemap strictly covering the coastal corridor bbox in EPSG:32628
corridor_reg = ee.Geometry.Rectangle([316000, 3096000, 374000, 3147000], 'EPSG:32628', False)
s2_25_corr = (
    ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(corridor_reg)
    .filterDate('2025-01-01', '2025-12-31')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
    .median()
)
u_bg = s2_25_corr.getThumbURL({
    'bands': ['B4', 'B3', 'B2'],
    'min': 200, 'max': 2600, 'gamma': 1.2,
    'region': corridor_reg,
    'dimensions': '1160x1020',
    'format': 'png',
    'crs': 'EPSG:32628'
})
r_bg = requests.get(u_bg, timeout=120)
r_bg.raise_for_status()
with open(os.path.join(CHIPS_DIR, 'corridor_s2_2025_bg.png'), 'wb') as f:
    f.write(r_bg.content)
print(f'Saved corridor_s2_2025_bg.png ({time.time()-t0:.1f}s)')
