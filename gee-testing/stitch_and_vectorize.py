import os
import glob
import shutil
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing'
TILES_DIR = os.path.join(OUT_DIR, '_tiles_10m')
VRT_PATH = os.path.join(OUT_DIR, '_mosaic.vrt')
TIF_PATH = os.path.join(OUT_DIR, 'tenerife_urban_expansion_2017_2025_10m.tif')
MASK3_TIF = os.path.join(OUT_DIR, '_class3_mask.tif')
RAW_GPKG = os.path.join(OUT_DIR, '_raw_patches.gpkg')
FINAL_GPKG = os.path.join(OUT_DIR, 'tenerife_rural_to_urban_patches_2017_2025.gpkg')

tiles = sorted(glob.glob(os.path.join(TILES_DIR, 'tile_*.tif')))
print(f'Stitching {len(tiles)} tiles...')

# 1. Build VRT & translate to compressed tiled GeoTIFF with NoData=0
vrt = gdal.BuildVRT(VRT_PATH, tiles, options=gdal.BuildVRTOptions(srcNodata=0, VRTNodata=0))
vrt = None

ds_out = gdal.Translate(
    TIF_PATH,
    VRT_PATH,
    options=gdal.TranslateOptions(
        format='GTiff',
        outputType=gdal.GDT_Byte,
        noData=0,
        creationOptions=['COMPRESS=DEFLATE', 'PREDICTOR=2', 'TILED=YES', 'BLOCKXSIZE=256', 'BLOCKYSIZE=256']
    )
)
# Build overviews (pyramids) for snappy QGIS rendering
ds_out.BuildOverviews('NEAREST', [2, 4, 8, 16, 32])

# Exact 10 m native stats
arr = ds_out.GetRasterBand(1).ReadAsArray()
gt = ds_out.GetGeoTransform()
px_m2 = abs(gt[1] * gt[5])
px_ha = px_m2 / 10000.0

n_rural = int(np.sum(arr == 1))
n_urb17 = int(np.sum(arr == 2))
n_exp = int(np.sum(arr == 3))
n_land = n_rural + n_urb17 + n_exp

print(f'Raster size: {arr.shape[1]} x {arr.shape[0]} px @ {abs(gt[1]):.1f} m')
print(f'Land area (10 m exact): {n_land * px_ha:.1f} ha ({n_land * px_ha / 100:.2f} km2)')
print(f'Existing Urban 2017 (class 2): {n_urb17 * px_ha:.1f} ha ({n_urb17 * px_ha / 100:.2f} km2)')
print(f'New Rural->Urban 2017-2025 (class 3, raw 10m): {n_exp * px_ha:.1f} ha ({n_exp * px_ha / 100:.2f} km2)')

# 2. Write binary mask of class 3 for clean polygonization
drv_tif = gdal.GetDriverByName('GTiff')
ds_m = drv_tif.Create(MASK3_TIF, arr.shape[1], arr.shape[0], 1, gdal.GDT_Byte, ['COMPRESS=DEFLATE'])
ds_m.SetGeoTransform(gt)
ds_m.SetProjection(ds_out.GetProjection())
band_m = ds_m.GetRasterBand(1)
band_m.WriteArray((arr == 3).astype(np.uint8))
band_m.SetNoDataValue(0)
ds_m.FlushCache()

# 3. Polygonize class 3 (8-connected)
if os.path.exists(RAW_GPKG):
    os.remove(RAW_GPKG)
drv_gpkg = ogr.GetDriverByName('GPKG')
ds_vec = drv_gpkg.CreateDataSource(RAW_GPKG)
srs = osr.SpatialReference()
srs.ImportFromWkt(ds_out.GetProjection())
lyr = ds_vec.CreateLayer('raw_patches', srs=srs, geom_type=ogr.wkbPolygon)
lyr.CreateField(ogr.FieldDefn('cls', ogr.OFTInteger))
gdal.Polygonize(band_m, band_m, lyr, 0, ['8CONNECTED=8'])
ds_vec = None
ds_m = None
ds_out = None

# 4. Filter patches >= 400 m2 (4 pixels), add area_m2 & area_ha, sort descending by area
if os.path.exists(FINAL_GPKG):
    os.remove(FINAL_GPKG)
src_ds = ogr.Open(RAW_GPKG)
src_lyr = src_ds.GetLayer(0)

feats = []
for feat in src_lyr:
    geom = feat.GetGeometryRef()
    if geom is None:
        continue
    area_m2 = geom.GetArea()
    if area_m2 >= 400.0:
        feats.append((area_m2, geom.Clone()))
src_ds = None

feats.sort(key=lambda x: x[0], reverse=True)

dst_ds = drv_gpkg.CreateDataSource(FINAL_GPKG)
dst_lyr = dst_ds.CreateLayer('rural_to_urban_2017_2025', srs=srs, geom_type=ogr.wkbPolygon)
dst_lyr.CreateField(ogr.FieldDefn('patch_id', ogr.OFTInteger))
dst_lyr.CreateField(ogr.FieldDefn('area_m2', ogr.OFTReal))
dst_lyr.CreateField(ogr.FieldDefn('area_ha', ogr.OFTReal))
dst_lyr.CreateField(ogr.FieldDefn('period', ogr.OFTString))

total_clean_ha = 0.0
for idx, (area_m2, geom) in enumerate(feats, start=1):
    f_out = ogr.Feature(dst_lyr.GetLayerDefn())
    f_out.SetField('patch_id', idx)
    f_out.SetField('area_m2', round(area_m2, 1))
    f_out.SetField('area_ha', round(area_m2 / 10000.0, 4))
    f_out.SetField('period', '2017-2025')
    f_out.SetGeometry(geom)
    dst_lyr.CreateFeature(f_out)
    total_clean_ha += area_m2 / 10000.0

dst_ds = None
print(f'Vector patches (>= 400 m2): {len(feats)} polygons, total area = {total_clean_ha:.1f} ha (largest patch = {feats[0][0]/10000.0:.2f} ha)')

# 5. Cleanup temporary files & tile folder
for tmp in [VRT_PATH, MASK3_TIF, RAW_GPKG]:
    if os.path.exists(tmp):
        os.remove(tmp)
shutil.rmtree(TILES_DIR, ignore_errors=True)
print('Cleanup complete!')
