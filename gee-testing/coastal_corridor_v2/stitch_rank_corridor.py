import os
import glob
import json
import shutil
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2'
TILES_DIR = os.path.join(OUT_DIR, '_tiles_10m_v2')
ZONES_32628 = os.path.join(OUT_DIR, 'coastal_zones_32628.geojson')
VRT_PATH = os.path.join(OUT_DIR, '_mosaic_v2.vrt')
TIF_PATH = os.path.join(OUT_DIR, 'coastal_urban_expansion_v2_2017_2025_10m.tif')
MASK3_TIF = os.path.join(OUT_DIR, '_class3_v2.tif')
RAW_GPKG = os.path.join(OUT_DIR, '_raw_v2.gpkg')
FINAL_GPKG = os.path.join(OUT_DIR, 'coastal_urban_expansion_v2_patches.gpkg')
URI_GPKG = os.path.join(OUT_DIR, 'coastal_urban_rural_interface_2017_2025.gpkg')

tiles = sorted(glob.glob(os.path.join(TILES_DIR, 'tile_*.tif')))
print(f'Stitching {len(tiles)} tiles and clipping to exact 12-municipality coastal corridor...')

vrt = gdal.BuildVRT(VRT_PATH, tiles, options=gdal.BuildVRTOptions(srcNodata=0, VRTNodata=0))
vrt = None

# Warp & clip exactly to coastal_zones_32628.geojson at 10 m
ds_out = gdal.Warp(
    TIF_PATH,
    VRT_PATH,
    options=gdal.WarpOptions(
        format='GTiff',
        xRes=10, yRes=10,
        targetAlignedPixels=True,
        cutlineDSName=ZONES_32628,
        cropToCutline=True,
        dstNodata=0,
        outputType=gdal.GDT_Byte,
        creationOptions=['COMPRESS=DEFLATE', 'PREDICTOR=2', 'TILED=YES', 'BLOCKXSIZE=256', 'BLOCKYSIZE=256']
    )
)
ds_out.BuildOverviews('NEAREST', [2, 4, 8, 16])

arr = ds_out.GetRasterBand(1).ReadAsArray()
gt = ds_out.GetGeoTransform()
proj_wkt = ds_out.GetProjection()
H, W = arr.shape
px_m2 = abs(gt[1] * gt[5])
px_ha = px_m2 / 10000.0
print(f'Clipped corridor raster: {W}x{H} @ 10 m | Total corridor pixels >0: {(arr > 0).sum() * px_ha / 100:.2f} km2')

# Rasterize municipality IDs onto the exact same grid so we get 100% exact per-municipality pixel stats
zones_ds = ogr.Open(ZONES_32628)
zones_lyr = zones_ds.GetLayer(0)
muni_geoms = []
muni_names = {}
mem_drv = ogr.GetDriverByName('Memory')
m_ds = mem_drv.CreateDataSource('m_mem')
srs_32628 = osr.SpatialReference()
srs_32628.ImportFromWkt(proj_wkt)
m_lyr = m_ds.CreateLayer('munis', srs=srs_32628, geom_type=ogr.wkbMultiPolygon)
m_lyr.CreateField(ogr.FieldDefn('mid', ogr.OFTInteger))

for idx, feat in enumerate(zones_lyr, start=1):
    name = feat.GetField('municipio')
    km2 = feat.GetField('coastal_km2')
    geom = feat.GetGeometryRef().Clone()
    muni_names[idx] = (name, km2)
    muni_geoms.append((idx, name, geom))
    nf = ogr.Feature(m_lyr.GetLayerDefn())
    nf.SetField('mid', idx)
    nf.SetGeometry(geom)
    m_lyr.CreateFeature(nf)

muni_ras_ds = gdal.GetDriverByName('MEM').Create('', W, H, 1, gdal.GDT_Byte)
muni_ras_ds.SetGeoTransform(gt)
muni_ras_ds.SetProjection(proj_wkt)
gdal.RasterizeLayer(muni_ras_ds, [1], m_lyr, options=['ATTRIBUTE=mid'])
muni_arr = muni_ras_ds.GetRasterBand(1).ReadAsArray()
muni_ras_ds = None
m_ds = None
zones_ds = None

# Write class 3 binary mask and polygonize
drv_tif = gdal.GetDriverByName('GTiff')
ds_m = drv_tif.Create(MASK3_TIF, W, H, 1, gdal.GDT_Byte, ['COMPRESS=DEFLATE'])
ds_m.SetGeoTransform(gt)
ds_m.SetProjection(proj_wkt)
band_m = ds_m.GetRasterBand(1)
band_m.WriteArray((arr == 3).astype(np.uint8))
band_m.SetNoDataValue(0)
ds_m.FlushCache()

if os.path.exists(RAW_GPKG):
    os.remove(RAW_GPKG)
drv_gpkg = ogr.GetDriverByName('GPKG')
ds_vec = drv_gpkg.CreateDataSource(RAW_GPKG)
lyr = ds_vec.CreateLayer('raw', srs=srs_32628, geom_type=ogr.wkbPolygon)
lyr.CreateField(ogr.FieldDefn('cls', ogr.OFTInteger))
gdal.Polygonize(band_m, band_m, lyr, 0, ['8CONNECTED=8'])
ds_vec = None
ds_m = None

# Coordinate transform 32628 -> 4326 for lon/lat metadata
srs_4326 = osr.SpatialReference()
srs_4326.ImportFromEPSG(4326)
srs_4326.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
ct_to_4326 = osr.CoordinateTransformation(srs_32628, srs_4326)

# Filter patches >= 400 m2 & assign municipality
src_ds = ogr.Open(RAW_GPKG)
src_lyr = src_ds.GetLayer(0)
patches = []
for feat in src_lyr:
    g = feat.GetGeometryRef()
    if g is None:
        continue
    area_m2 = g.GetArea()
    if area_m2 < 400.0:
        continue
    c = g.Centroid()
    cx, cy = c.GetX(), c.GetY()
    # Lookup municipality by centroid intersection
    mname = 'Unknown'
    for _, nm, mg in muni_geoms:
        if mg.Contains(c) or mg.Intersects(g):
            mname = nm
            break
    lon, lat, _ = ct_to_4326.TransformPoint(cx, cy)
    patches.append({
        'municipio': mname,
        'area_m2': round(area_m2, 1),
        'area_ha': round(area_m2 / 10000.0, 4),
        'cx': round(cx, 1),
        'cy': round(cy, 1),
        'lon': round(lon, 5),
        'lat': round(lat, 5),
        'geom': g.Clone()
    })
src_ds = None

patches.sort(key=lambda p: p['area_m2'], reverse=True)

# Write final GeoPackage
if os.path.exists(FINAL_GPKG):
    os.remove(FINAL_GPKG)
dst_ds = drv_gpkg.CreateDataSource(FINAL_GPKG)
dst_lyr = dst_ds.CreateLayer('true_urban_expansion_v2_2017_2025', srs=srs_32628, geom_type=ogr.wkbPolygon)
for fn, ft in [
    ('patch_id', ogr.OFTInteger),
    ('municipio', ogr.OFTString),
    ('area_m2', ogr.OFTReal),
    ('area_ha', ogr.OFTReal),
    ('lon', ogr.OFTReal),
    ('lat', ogr.OFTReal),
    ('period', ogr.OFTString)
]:
    dst_lyr.CreateField(ogr.FieldDefn(fn, ft))

for i, p in enumerate(patches, start=1):
    p['patch_id'] = i
    f = ogr.Feature(dst_lyr.GetLayerDefn())
    f.SetField('patch_id', i)
    f.SetField('municipio', p['municipio'])
    f.SetField('area_m2', p['area_m2'])
    f.SetField('area_ha', p['area_ha'])
    f.SetField('lon', p['lon'])
    f.SetField('lat', p['lat'])
    f.SetField('period', '2017-2025')
    f.SetGeometry(p['geom'])
    dst_lyr.CreateFeature(f)
dst_ds = None

# Build Urban-Rural Interface (URI) morphological boundary lines (2017 vs 2025)
# Simple fast circular morphological closing (radius 100 m = 10 px) via FFT/box dilation-erosion in NumPy
def disk_morph(mask, r=10, op='dilate'):
    # Separable approximation with octagon-like passes (fast in pure numpy!)
    out = mask.copy()
    if op == 'erode':
        out = ~out
    # 2 passes of box r/2 approximates smooth disk
    k = max(1, r)
    # Horizontal
    cs = np.pad(out.astype(np.int32), ((0, 0), (k, k)), mode='constant').cumsum(axis=1)
    h_dil = (cs[:, 2*k:] - cs[:, :-2*k]) > 0
    # Vertical
    cs2 = np.pad(h_dil.astype(np.int32), ((k, k), (0, 0)), mode='constant').cumsum(axis=0)
    v_dil = (cs2[2*k:, :] - cs2[:-2*k, :]) > 0
    return ~v_dil if op == 'erode' else v_dil

def urban_envelope(u_mask):
    # Close 80m gaps (streets/yards), then remove tiny isolated noise (< 50m)
    closed = disk_morph(disk_morph(u_mask, r=8, op='dilate'), r=8, op='erode')
    return closed

u17_env = urban_envelope(arr == 2)
u25_env = urban_envelope((arr == 2) | (arr == 3))

if os.path.exists(URI_GPKG):
    os.remove(URI_GPKG)
uri_ds = drv_gpkg.CreateDataSource(URI_GPKG)

for yr_label, env_mask in [('uri_2017', u17_env), ('uri_2025', u25_env)]:
    tmp_r = gdal.GetDriverByName('MEM').Create('', W, H, 1, gdal.GDT_Byte)
    tmp_r.SetGeoTransform(gt)
    tmp_r.SetProjection(proj_wkt)
    b = tmp_r.GetRasterBand(1)
    b.WriteArray(env_mask.astype(np.uint8))
    b.SetNoDataValue(0)
    mem_v = mem_drv.CreateDataSource('v_mem')
    pl = mem_v.CreateLayer('p', srs=srs_32628, geom_type=ogr.wkbPolygon)
    pl.CreateField(ogr.FieldDefn('v', ogr.OFTInteger))
    gdal.Polygonize(b, b, pl, 0, [])
    # Save boundary lines of polygons >= 2 ha (real urban settlements)
    line_lyr = uri_ds.CreateLayer(yr_label, srs=srs_32628, geom_type=ogr.wkbMultiLineString)
    line_lyr.CreateField(ogr.FieldDefn('year', ogr.OFTInteger))
    line_lyr.CreateField(ogr.FieldDefn('cluster_ha', ogr.OFTReal))
    yr_int = 2017 if '2017' in yr_label else 2025
    for pf in pl:
        pg = pf.GetGeometryRef()
        if pg is None or pg.GetArea() < 20000.0:
            continue
        bnd = pg.Boundary()
        if bnd.GetGeometryType() == ogr.wkbLineString:
            mls = ogr.Geometry(ogr.wkbMultiLineString)
            mls.AddGeometry(bnd)
            bnd = mls
        lf = ogr.Feature(line_lyr.GetLayerDefn())
        lf.SetField('year', yr_int)
        lf.SetField('cluster_ha', round(pg.GetArea() / 10000.0, 2))
        lf.SetGeometry(bnd)
        line_lyr.CreateFeature(lf)
    mem_v = None
    tmp_r = None
uri_ds = None
ds_out = None

# Per-municipality scoreboard
scoreboard = []
for mid, (mname, km2) in muni_names.items():
    m_mask = (muni_arr == mid)
    u17_ha = float(np.sum(m_mask & (arr == 2)) * px_ha)
    exp_raw_ha = float(np.sum(m_mask & (arr == 3)) * px_ha)
    mp = [p for p in patches if p['municipio'] == mname]
    exp_clean_ha = sum(p['area_ha'] for p in mp)
    scoreboard.append({
        'municipio': mname,
        'corridor_km2': round(km2, 2),
        'urban_2017_ha': round(u17_ha, 1),
        'expansion_raw_ha': round(exp_raw_ha, 2),
        'expansion_clean_ha': round(exp_clean_ha, 2),
        'patch_count': len(mp),
        'largest_patch_ha': round(mp[0]['area_ha'], 2) if mp else 0.0,
        'growth_pct': round(100.0 * exp_clean_ha / max(u17_ha, 0.1), 2),
        'top_patches': [
            {k: p[k] for k in ['patch_id', 'area_m2', 'area_ha', 'cx', 'cy', 'lon', 'lat']}
            for p in mp[:6]
        ]
    })

scoreboard.sort(key=lambda r: r['expansion_clean_ha'], reverse=True)

print('\n=== 12 COASTAL CORRIDOR MUNICIPALITIES — TRUE URBAN EXPANSION v2 (2017 -> 2025) ===')
print(f"{'Rank':>4s} {'Municipio':24s} {'Urb17(ha)':>10s} {'NewV2(ha)':>10s} {'Patches':>8s} {'Max(ha)':>8s} {'Growth%':>8s}")
for rank, row in enumerate(scoreboard, start=1):
    print(f"{rank:4d} {row['municipio']:24s} {row['urban_2017_ha']:10.1f} {row['expansion_clean_ha']:10.2f} {row['patch_count']:8d} {row['largest_patch_ha']:8.2f} {row['growth_pct']:7.2f}%")

tot_u17 = sum(r['urban_2017_ha'] for r in scoreboard)
tot_exp = sum(r['expansion_clean_ha'] for r in scoreboard)
tot_pts = sum(r['patch_count'] for r in scoreboard)
print(f"\nTOTAL CORRIDOR: Urban 2017 = {tot_u17:.1f} ha | New True Urban v2 = {tot_exp:.2f} ha ({tot_pts} patches >= 400 m2)")

with open(os.path.join(OUT_DIR, 'corridor_v2_scoreboard.json'), 'w', encoding='utf-8') as f:
    json.dump(scoreboard, f, indent=2, ensure_ascii=False)

# Cleanup temp files
for tmp in [VRT_PATH, MASK3_TIF, RAW_GPKG]:
    if os.path.exists(tmp):
        os.remove(tmp)
shutil.rmtree(TILES_DIR, ignore_errors=True)
print('Done & cleaned up temp tiles!')
