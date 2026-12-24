import ee
import os
import json
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

t0 = time.time()
OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2'
TILES_DIR = os.path.join(OUT_DIR, '_tiles_10m_v2')
os.makedirs(TILES_DIR, exist_ok=True)

with open(os.path.join(OUT_DIR, 'centroids_v2.json')) as f:
    centroids = json.load(f)

with open(os.path.join(OUT_DIR, 'coastal_zones_32628.geojson'), encoding='utf-8') as f:
    zones_gj = json.load(f)

# Compute bounding boxes of the 12 coastal polygons in EPSG:32628 to filter tiles locally (instant!)
def geom_bbox(geom):
    xs, ys = [], []
    def walk(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for item in c:
                walk(item)
    walk(geom['coordinates'])
    return min(xs), min(ys), max(xs), max(ys)

# Use exact polygon bboxes (and fine ring vertices) to select only tiles intersecting the 2.5 km coastal strip
# Even cleaner: let's check via shapely or GEE reduceRegions against the 12-municipality union!
ee.Initialize(project='gee-test-518516')
band_names = [f'A{i:02d}' for i in range(64)]

# Load 12 coastal zones into EE (simplify to 50 m for fast intersection test; exact clip happens locally in GDAL!)
with open(os.path.join(OUT_DIR, 'coastal_zones_4326.geojson'), encoding='utf-8') as f:
    zones_4326 = json.load(f)

ee_zones = ee.FeatureCollection([
    ee.Feature(ee.Geometry(feat['geometry']).simplify(50), {'municipio': feat['properties']['municipio']})
    for feat in zones_4326['features']
])
corridor_geom = ee_zones.geometry()

# Grid covering exact extent of coastal_zones_2500m: E=[318000, 373000], N=[3098000, 3147500] in 5.5 km tiles
E_MIN, E_MAX = 318000, 373000
N_MIN, N_MAX = 3098000, 3147500
STEP = 5500

grid_feats = []
tile_defs = {}
tid = 0
for e in range(E_MIN, E_MAX, STEP):
    for n in range(N_MIN, N_MAX, STEP):
        tid += 1
        g = ee.Geometry.Rectangle([e, n, e + STEP, n + STEP], 'EPSG:32628', False)
        grid_feats.append(ee.Feature(g, {'tid': tid}))
        tile_defs[tid] = (e, n, e + STEP, n + STEP)

# Filter to tiles intersecting the 12-municipality coastal corridor (1 fast GEE call)
inter = ee.FeatureCollection(grid_feats).filterBounds(corridor_geom).aggregate_array('tid').getInfo()
corridor_tids = sorted(inter)
print(f'Grid tiles: {len(tile_defs)}, Coastal corridor tiles to export @ 10 m: {len(corridor_tids)} ({time.time()-t0:.1f}s)', flush=True)

# Build v2 Multi-Sensor True Urban Expansion model in GEE
emb_col = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL')
e17_all = emb_col.filterDate('2017-01-01', '2018-01-01').mosaic().select(band_names).toFloat()
e25_all = emb_col.filterDate('2025-01-01', '2026-01-01').mosaic().select(band_names).toFloat()

wc_land = ee.ImageCollection('ESA/WorldCover/v200').first().neq(80)

def dot_vec(img, vec):
    return img.multiply(ee.Image.constant(vec).rename(band_names).toFloat()).reduce(ee.Reducer.sum())

# Negative classes include explicit Tenerife Greenhouse & Solar Park centroids + all 5 natural/crop classes
neg_keys = ['greenhouse', 'solar_park', 'nat_10', 'nat_20', 'nat_30', 'nat_40', 'nat_60']

def urban_margin_v2(img):
    sim_u = dot_vec(img, centroids['urban_pure'])
    sim_neg = ee.Image.cat([dot_vec(img, centroids[k]) for k in neg_keys]).reduce(ee.Reducer.max())
    return sim_u.subtract(sim_neg)

m17 = urban_margin_v2(e17_all).updateMask(wc_land)
m25 = urban_margin_v2(e25_all).updateMask(wc_land)
chg = ee.Image(1).subtract(e17_all.multiply(e25_all).reduce(ee.Reducer.sum())).updateMask(wc_land)

# Sentinel-2 10 m NDVI (2017 vs 2025) to reject new green parks, lawns, and orchards
def s2_ndvi(year):
    med = (
        ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
        .filterBounds(corridor_geom)
        .filterDate(f'{year}-01-01', f'{year+1}-01-01')
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
        .select(['B4', 'B8'])
        .median()
    )
    return med.normalizedDifference(['B8', 'B4'])

ndvi_17 = s2_ndvi(2017)
ndvi_25 = s2_ndvi(2025)
not_greening = ndvi_25.lt(0.22).And(ndvi_25.subtract(ndvi_17).lt(0.05))

# Sentinel-1 10 m SAR VV (2025) to reject weak-scattering solar arrays and flat dirt grading
s1_vv_25 = (
    ee.ImageCollection('COPERNICUS/S1_GRD')
    .filterBounds(corridor_geom)
    .filterDate('2025-01-01', '2026-01-01')
    .filter(ee.Filter.eq('instrumentMode', 'IW'))
    .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
    .select('VV')
    .median()
)
rigid_structure = s1_vv_25.gt(-10.5)

# Also explicitly ensure 2025 pixel is closer to urban_pure than to greenhouse (extra safety margin +0.02)
sim_u_25 = dot_vec(e25_all, centroids['urban_pure'])
sim_gh_25 = dot_vec(e25_all, centroids['greenhouse'])
sim_sol_25 = dot_vec(e25_all, centroids['solar_park'])
not_gh_or_solar = sim_u_25.subtract(sim_gh_25).gt(0.025).And(sim_u_25.subtract(sim_sol_25).gt(0.04))

# Class codes:
# 0 = Ocean / Outside
# 1 = Rural / Non-urban land (incl. greenhouses, solar, parks)
# 2 = Existing True Urban (2017)
# 3 = New True Urban Expansion (2017 -> 2025, v2 filtered)
# 4 = Non-urban human/surface change rejected by v2 (greenhouses / solar / parks / grading) -> diagnostic!
raw_v1_like = m17.lt(-0.015).And(m25.gt(-0.05)).And(chg.gt(0.12))
true_urban_17 = m17.gt(0.015).And(ndvi_17.lt(0.26))
true_urban_exp = (
    m17.lt(-0.015)
    .And(m25.gt(0.015))
    .And(chg.gt(0.10))
    .And(not_greening)
    .And(rigid_structure)
    .And(not_gh_or_solar)
)

cls_v2 = (
    ee.Image(0)
    .where(wc_land, 1)
    .where(wc_land.And(true_urban_17), 2)
    .where(wc_land.And(true_urban_exp), 3)
    .uint8()
)

def download_tile(tid_val):
    out_path = os.path.join(TILES_DIR, f'tile_{tid_val:03d}.tif')
    if os.path.exists(out_path) and os.path.getsize(out_path) > 300:
        return tid_val, True, 'cached'
    e0, n0, e1, n1 = tile_defs[tid_val]
    reg = ee.Geometry.Rectangle([e0, n0, e1, n1], 'EPSG:32628', False)
    for attempt in range(4):
        try:
            url = cls_v2.getDownloadURL({
                'region': reg,
                'scale': 10,
                'crs': 'EPSG:32628',
                'format': 'GEO_TIFF'
            })
            r = requests.get(url, timeout=150)
            if r.status_code == 200 and len(r.content) > 200:
                with open(out_path, 'wb') as f:
                    f.write(r.content)
                return tid_val, True, f'{len(r.content)}B'
            err = r.text[:200]
        except Exception as ex:
            err = str(ex)[:200]
        time.sleep(3.0 * (attempt + 1))
    return tid_val, False, err

ok_count = 0
fail_list = []
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(download_tile, t): t for t in corridor_tids}
    for fut in as_completed(futs):
        tid_val, ok, msg = fut.result()
        if ok:
            ok_count += 1
        else:
            fail_list.append((tid_val, msg))
        if (ok_count + len(fail_list)) % 8 == 0 or (ok_count + len(fail_list)) == len(corridor_tids):
            print(f'Progress: {ok_count}/{len(corridor_tids)} ok, {len(fail_list)} failed ({time.time()-t0:.1f}s)', flush=True)

if fail_list:
    print('FAILED TILES:', fail_list)
    raise SystemExit(1)

print(f'All {ok_count} coastal corridor 10 m tiles downloaded in {time.time()-t0:.1f}s!')
