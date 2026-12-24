import numpy as np
from osgeo import gdal

gdal.UseExceptions()

checks = [
    ('Adeje #1 (12.27 ha)', r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38001_adeje_ortho_32628.vrt', 328564.2, 3111939.4, 350),
    ('Adeje #2 (2.94 ha)',  r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38001_adeje_ortho_32628.vrt', 330664.8, 3106394.1, 250),
    ('Adeje #13 (0.87 ha)', r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38001_adeje_ortho_32628.vrt', 324862.1, 3113484.0, 250),
    ('Granadilla #3 (2.15 ha)', r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38017_granadilla_de_abona_ortho_32628.vrt', 352317.0, 3106874.0, 250),
    ('Granadilla #4 (1.81 ha)', r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38017_granadilla_de_abona_ortho_32628.vrt', 346461.9, 3101750.1, 250),
    ('Granadilla #7 (1.44 ha)', r'c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\38017_granadilla_de_abona_ortho_32628.vrt', 348725.3, 3105885.5, 250),
]

for label, vrt, cx, cy, half in checks:
    ds = gdal.Open(vrt)
    win = gdal.Translate('', ds, options=gdal.TranslateOptions(
        format='MEM',
        projWin=[cx - half, cy + half, cx + half, cy - half],
        width=200, height=200
    ))
    arr = win.ReadAsArray()
    # Check non-zero coverage (if 4 bands, alpha > 0, else RGB > 0)
    if arr.shape[0] >= 4:
        cov = (arr[3] > 0).mean() * 100
    else:
        cov = (arr.max(axis=0) > 0).mean() * 100
    print(f'{label:26s} -> VRT coverage: {cov:5.1f}%')
