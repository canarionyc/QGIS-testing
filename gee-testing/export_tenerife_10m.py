import ee
import os
import json
import time
import shutil
import requests
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

t0 = time.time()
OUT_DIR = r'C:\dev\QGIS-testing\gee-testing'
TILES_DIR = os.path.join(OUT_DIR, '_tiles_10m')
os.makedirs(TILES_DIR, exist_ok=True)

# Copy centroids.json into gee-testing if not already there
src_centroids = r'c:\dev\QGIS-testing\gee_tenerife\centroids.json'
dst_centroids = os.path.join(OUT_DIR, 'centroids.json')
if os.path.exists(src_centroids) and not os.path.exists(dst_centroids):
    shutil.copyfile(src_centroids, dst_centroids)

with open(dst_centroids) as f:
    centroids = {int(k): v for k, v in json.load(f).items()}

ee.Initialize(project='gee-test-518516')
band_names = [f'A{i:02d}' for i in range(64)]

# UTM 28N (EPSG:32628) grid covering all of Tenerife in 5.5 km x 5.5 km tiles (550x550 px @ 10m)
E_MIN, E_MAX = 310000, 392500
N_MIN, N_MAX = 3097000, 3163000
STEP = 5500

grid_feats = []
tile_defs = {}
tid = 0
for e in range(E_MIN, E_MAX, STEP):
    for n in range(N_MIN, N_MAX, STEP):
        tid += 1
        geom = ee.Geometry.Rectangle([e, n, e + STEP, n + STEP], 'EPSG:32628', False)
        grid_feats.append(ee.Feature(geom, {'tid': tid}))
        tile_defs[tid] = (e, n, e + STEP, n + STEP)

# Step 1: Identify only tiles that contain Tenerife land (1 fast GEE call at 250 m scale)
wc_full = ee.ImageCollection('ESA/WorldCover/v200').first()
land_full = wc_full.neq(80).rename('land')
check = land_full.reduceRegions(
    collection=ee.FeatureCollection(grid_feats),
    reducer=ee.Reducer.max(),
    scale=250
).getInfo()

land_tids = sorted([f['properties']['tid'] for f in check['features'] if (f['properties'].get('max') or 0) > 0])
print(f'Total grid tiles: {len(tile_defs)}, Land tiles to export at 10 m: {len(land_tids)} ({time.time()-t0:.1f}s)')

# Build reusable EE image graph (evaluated per tile)
emb_col = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL')
e17_all = emb_col.filterDate('2017-01-01', '2018-01-01').mosaic().select(band_names).toFloat()
e25_all = emb_col.filterDate('2025-01-01', '2026-01-01').mosaic().select(band_names).toFloat()

def dot_vec(img, vec):
    return img.multiply(ee.Image.constant(vec).rename(band_names).toFloat()).reduce(ee.Reducer.sum())

def urban_margin(img):
    sim_u = dot_vec(img, centroids[50])
    sim_r = ee.Image.cat([dot_vec(img, centroids[c]) for c in [10, 20, 30, 40, 60]]).reduce(ee.Reducer.max())
    return sim_u.subtract(sim_r)

m17_all = urban_margin(e17_all).updateMask(land_full)
m25_all = urban_margin(e25_all).updateMask(land_full)
chg_all = ee.Image(1).subtract(e17_all.multiply(e25_all).reduce(ee.Reducer.sum())).updateMask(land_full)

# Class codes: 0=Ocean/NoData, 1=Rural land, 2=Existing Urban (2017), 3=New Rural->Urban (2017-2025)
cls_all = (
    ee.Image(0)
    .where(land_full, 1)
    .where(land_full.And(m17_all.gt(0.0)), 2)
    .where(land_full.And(m17_all.lt(-0.02)).And(m25_all.gt(0.02)).And(chg_all.gt(0.10)), 3)
    .uint8()
)

def download_tile(tid_val):
    out_path = os.path.join(TILES_DIR, f'tile_{tid_val:03d}.tif')
    if os.path.exists(out_path) and os.path.getsize(out_path) > 500:
        return tid_val, True, 'cached'
    e0, n0, e1, n1 = tile_defs[tid_val]
    reg = ee.Geometry.Rectangle([e0, n0, e1, n1], 'EPSG:32628', False)
    for attempt in range(4):
        try:
            url = cls_all.getDownloadURL({
                'region': reg,
                'scale': 10,
                'crs': 'EPSG:32628',
                'format': 'GEO_TIFF'
            })
            r = requests.get(url, timeout=120)
            if r.status_code == 200 and len(r.content) > 200:
                with open(out_path, 'wb') as f:
                    f.write(r.content)
                return tid_val, True, f'{len(r.content)}B'
            err = r.text[:160]
        except Exception as ex:
            err = str(ex)[:160]
        time.sleep(2.5 * (attempt + 1))
    return tid_val, False, err

ok_count = 0
fail_list = []
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = {ex.submit(download_tile, t): t for t in land_tids}
    for fut in as_completed(futs):
        tid_val, ok, msg = fut.result()
        if ok:
            ok_count += 1
        else:
            fail_list.append((tid_val, msg))
        if (ok_count + len(fail_list)) % 15 == 0 or (ok_count + len(fail_list)) == len(land_tids):
            print(f'Progress: {ok_count}/{len(land_tids)} ok, {len(fail_list)} failed ({time.time()-t0:.1f}s)', flush=True)

if fail_list:
    print('FAILED TILES:', fail_list)
    raise SystemExit(1)

print(f'All {ok_count} 10 m tiles downloaded in {time.time()-t0:.1f}s! Stitching via GDAL...')
