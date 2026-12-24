import os
import numpy as np
from osgeo import gdal

gdal.UseExceptions()
OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\viirs_nightlights'

for fn in ['tenerife_viirs_2015.tif', 'tenerife_viirs_2025.tif', 'tenerife_viirs_delta_2015_2025.tif']:
    p = os.path.join(OUT_DIR, fn)
    ds = gdal.Open(p, gdal.GA_Update)
    b = ds.GetRasterBand(1)
    b.SetNoDataValue(-9999.0)
    arr = b.ReadAsArray()
    v = arr[(arr > -9000) & np.isfinite(arr)]
    print(f'{fn}: shape={arr.shape}, min={v.min():.2f}, p50={np.median(v):.2f}, p95={np.percentile(v,95):.2f}, max={v.max():.2f}')
    ds = None

SOUTH_BBOX = [-16.86, 27.99, -16.43, 28.25]

def warp_s(src, alg='bilinear', nd=-9999.0, dst_nd=np.nan):
    ds = gdal.Warp(
        '', src, format='MEM', dstSRS='EPSG:4326',
        outputBounds=SOUTH_BBOX, width=640, height=420,
        resampleAlg=alg, srcNodata=nd, dstNodata=dst_nd
    )
    a = ds.GetRasterBand(1).ReadAsArray()
    ds = None
    return a

r15 = warp_s(os.path.join(OUT_DIR, 'tenerife_viirs_2015.tif'))
r25 = warp_s(os.path.join(OUT_DIR, 'tenerife_viirs_2025.tif'))
delta = warp_s(os.path.join(OUT_DIR, 'tenerife_viirs_delta_2015_2025.tif'))
cls = warp_s(r'C:\dev\QGIS-testing\gee-testing\tenerife_urban_expansion_2017_2025_10m.tif', 'nearest', 0, 0)

np.savez(os.path.join(OUT_DIR, '_south_arrays.npz'), r15=r15, r25=r25, delta=delta, cls=cls)
print('Saved _south_arrays.npz cleanly!')
