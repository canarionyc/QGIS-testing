import os
import numpy as np
from osgeo import gdal, ogr

gdal.UseExceptions()
ogr.UseExceptions()

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2'
CHIPS_DIR = os.path.join(OUT_DIR, '_before_2017')
CORR_DIR = r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor'

# 1. Export vector patches to GeoJSON (EPSG:32628) for pure-Python matplotlib reading
gpkg = os.path.join(OUT_DIR, 'coastal_urban_expansion_v2_patches.gpkg')
gj = os.path.join(CHIPS_DIR, 'patches_32628.geojson')
if os.path.exists(gj):
    os.remove(gj)
gdal.VectorTranslate(gj, gpkg, options=gdal.VectorTranslateOptions(format='GeoJSON'))

# 2. Warp corridor 10m raster onto exact corridor_s2_2025_bg grid (1160x1020) and save as uint8 PNG
tif = os.path.join(OUT_DIR, 'coastal_urban_expansion_v2_2017_2025_10m.tif')
gdal.Warp(
    os.path.join(CHIPS_DIR, 'corridor_v2_aligned.tif'),
    tif,
    options=gdal.WarpOptions(
        format='GTiff',
        outputBounds=[316000.0, 3096000.0, 374000.0, 3147000.0],
        width=1160, height=1020,
        resampleAlg='max',
        dstNodata=0,
        outputType=gdal.GDT_Byte
    )
)

# 3. Crop the 6 high-res 12.5 cm GRAFCAN orthophoto windows at 1200x1200 px!
sites = [
    ('adeje_p1',      os.path.join(CORR_DIR, '38001_adeje_ortho_32628.vrt'),               328564.0, 3111939.0, 420),
    ('adeje_p2',      os.path.join(CORR_DIR, '38001_adeje_ortho_32628.vrt'),               330665.0, 3106394.0, 280),
    ('adeje_p13',     os.path.join(CORR_DIR, '38001_adeje_ortho_32628.vrt'),               324845.0, 3113405.0, 280),
    ('granadilla_p3', os.path.join(CORR_DIR, '38017_granadilla_de_abona_ortho_32628.vrt'), 352380.0, 3106900.0, 300),
    ('granadilla_p4', os.path.join(CORR_DIR, '38017_granadilla_de_abona_ortho_32628.vrt'), 346462.0, 3101750.0, 280),
    ('granadilla_p7', os.path.join(CORR_DIR, '38017_granadilla_de_abona_ortho_32628.vrt'), 348725.0, 3105886.0, 280),
]

for sid, vrt, cx, cy, half in sites:
    out_png = os.path.join(CHIPS_DIR, f'{sid}_grafcan.png')
    gdal.Translate(
        out_png,
        vrt,
        options=gdal.TranslateOptions(
            format='PNG',
            bandList=[1, 2, 3],
            projWin=[cx - half, cy + half, cx + half, cy - half],
            width=1200, height=1200,
            resampleAlg='bilinear'
        )
    )
    print('Cropped GRAFCAN 12.5 cm ->', out_png)
