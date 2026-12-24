import ee
import os
import json
import time
import shutil
import requests
import numpy as np
from io import BytesIO
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.gridspec import GridSpec

t0 = time.time()
OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\viirs_nightlights'
ART_DIR = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314'
os.makedirs(OUT_DIR, exist_ok=True)

ee.Initialize(project='gee-test-518516')

# Regions
TENERIFE_BBOX = [-16.95, 27.98, -16.10, 28.60]
SOUTH_BBOX = [-16.86, 27.99, -16.43, 28.25]  # Guia de Isora -> Adeje -> Arona -> San Miguel -> Granadilla
METRO_BBOX = [-16.39, 28.41, -16.21, 28.53]  # Santa Cruz -> La Laguna

tenerife = ee.Geometry.Rectangle(TENERIFE_BBOX)
south_geom = ee.Geometry.Rectangle(SOUTH_BBOX)
metro_geom = ee.Geometry.Rectangle(METRO_BBOX)

# Land mask from ESA WorldCover (clean coastline, excludes ocean glow/boats)
wc = ee.ImageCollection('ESA/WorldCover/v200').first()
land_mask = wc.neq(80)

# Consistent monthly VIIRS stray-light-corrected collection (2015..2025)
viirs_m = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG').filterBounds(tenerife)

def annual_viirs(year):
    col = (
        viirs_m
        .filterDate(f'{year}-01-01', f'{year+1}-01-01')
        .map(lambda img: img.select('avg_rad').updateMask(img.select('cf_cvg').gt(0)))
    )
    # Median across 12 months removes ephemeral clouds/boats/fires
    return col.median().max(0).toFloat()

years = list(range(2015, 2026))
img_2015 = annual_viirs(2015).updateMask(land_mask)
img_2025 = annual_viirs(2025).updateMask(land_mask)
img_delta = img_2025.subtract(img_2015).rename('delta_rad').updateMask(land_mask)

# 1. Compute 11-year Sum-of-Lights (SOL) time series for South Tenerife vs Metro North vs Whole Island
print(f'Computing 2015-2025 annual VIIRS time series... ({time.time()-t0:.1f}s)')
zones_fc = ee.FeatureCollection([
    ee.Feature(south_geom, {'zone': 'South_Tenerife'}),
    ee.Feature(metro_geom, {'zone': 'Metro_North'}),
    ee.Feature(tenerife, {'zone': 'All_Tenerife'}),
    ee.Feature(ee.Geometry.Rectangle([-16.77, 28.06, -16.69, 28.14]), {'zone': 'Adeje_Costa'}),
    ee.Feature(ee.Geometry.Rectangle([-16.73, 28.00, -16.61, 28.09]), {'zone': 'Arona_Chafiras'}),
    ee.Feature(ee.Geometry.Rectangle([-16.59, 28.02, -16.46, 28.13]), {'zone': 'Granadilla_SanIsidro'}),
])

ts_images = ee.Image.cat([annual_viirs(y).updateMask(land_mask).rename(f'y{y}') for y in years])
ts_res = ts_images.reduceRegions(
    collection=zones_fc,
    reducer=ee.Reducer.sum(),
    scale=463.83  # native VIIRS ~15 arcsec
).getInfo()

ts_data = {}
for f in ts_res['features']:
    p = f['properties']
    z = p['zone']
    ts_data[z] = {str(y): round(float(p.get(f'y{y}', 0.0)), 1) for y in years}

with open(os.path.join(OUT_DIR, 'viirs_timeseries_2015_2025.json'), 'w') as f:
    json.dump(ts_data, f, indent=2)

print('=== SUM OF LIGHTS (nW/cm2/sr summed over 463m land pixels) ===')
for z in ['South_Tenerife', 'Metro_North', 'All_Tenerife', 'Adeje_Costa', 'Arona_Chafiras', 'Granadilla_SanIsidro']:
    v15 = ts_data[z]['2015']
    v20 = ts_data[z]['2020']
    v25 = ts_data[z]['2025']
    pct = 100.0 * (v25 - v15) / max(v15, 1.0)
    print(f'  {z:22s}: 2015={v15:8.1f}  2020={v20:8.1f}  2025={v25:8.1f}  ({pct:+.1f}%)')

# 2. Export GeoTIFFs (EPSG:32628, 450 m native resolution) for QGIS
print(f'Exporting GeoTIFFs to {OUT_DIR}... ({time.time()-t0:.1f}s)')
utm_region = ee.Geometry.Rectangle([310000, 3097000, 392500, 3163000], 'EPSG:32628', False)

exports = [
    ('tenerife_viirs_2015.tif', img_2015.unmask(-9999)),
    ('tenerife_viirs_2025.tif', img_2025.unmask(-9999)),
    ('tenerife_viirs_delta_2015_2025.tif', img_delta.unmask(-9999)),
]
for fname, im in exports:
    url = im.getDownloadURL({'region': utm_region, 'scale': 450, 'crs': 'EPSG:32628', 'format': 'GEO_TIFF'})
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    out_p = os.path.join(OUT_DIR, fname)
    with open(out_p, 'wb') as f:
        f.write(r.content)
    print(f'  Saved {fname} ({len(r.content)//1024} KB)')

# 3. Fetch crisp gridded arrays for South Tenerife visual (EPSG:4326, ~90m resampled smooth view + hillshade/S2 context)
# Get raw Float32 GeoTIFF for South Tenerife at 200 m (smooth crisp plot) + S2 dark basemap + land mask
print(f'Fetching South Tenerife map arrays... ({time.time()-t0:.1f}s)')
s_stack = ee.Image.cat([
    img_2015.unmask(0).rename('r15'),
    img_2025.unmask(0).rename('r25'),
    land_mask.unmask(0).toFloat().rename('land')
])
url_south_tif = s_stack.getDownloadURL({
    'region': south_geom,
    'dimensions': '640x420',
    'crs': 'EPSG:4326',
    'format': 'GEO_TIFF'
})
south_tif_path = os.path.join(OUT_DIR, '_south_vis.tif')
open(south_tif_path, 'wb').write(requests.get(url_south_tif, timeout=90).content)

# Dark hillshade from SRTM 30m for crisp South Tenerife volcanic relief (Teide slope, barrancos, coast)
srtm = ee.Image('USGS/SRTMGL1_003').clip(south_geom)
hs = ee.Terrain.hillshade(srtm, azimuth=315, elevation=35).updateMask(land_mask).unmask(0)
url_hs = hs.getThumbURL({'region': south_geom, 'dimensions': '640x420', 'crs': 'EPSG:4326', 'min': 0, 'max': 255, 'format': 'png'})
hs_arr = np.array(Image.open(BytesIO(requests.get(url_hs, timeout=90).content)).convert('L')).astype(float) / 255.0

# Read multi-band GeoTIFF using PIL/tifffile? Use OSGeo4W or numpy via tifffile/rasterio? Check what's available -> save as separate 16-bit/float via PIL or read with tifffile!
# Actually, let's check if PIL reads multi-band float TIFF; if not, download 3 tiny PNGs or read via C:\Python312!
# Even cleaner: download r15, r25, land as separate 1-band float32 TIFFs (PIL reads 1-band float32 TIFF natively!)
def fetch_1band_tif(im, dims='640x420'):
    u = im.getDownloadURL({'region': south_geom, 'dimensions': dims, 'crs': 'EPSG:4326', 'format': 'GEO_TIFF'})
    b = requests.get(u, timeout=90).content
    return np.array(Image.open(BytesIO(b)), dtype=np.float32)

r15 = fetch_1band_tif(img_2015.unmask(0))
r25 = fetch_1band_tif(img_2025.unmask(0))
lnd = fetch_1band_tif(land_mask.unmask(0).toFloat()) > 0.5
if os.path.exists(south_tif_path):
    os.remove(south_tif_path)

delta = (r25 - r15) * lnd

# Find coastline contour for crisp thin line
H, W = r25.shape
def ll_to_px(lon, lat):
    x = (lon - SOUTH_BBOX[0]) / (SOUTH_BBOX[2] - SOUTH_BBOX[0]) * W
    y = (SOUTH_BBOX[3] - lat) / (SOUTH_BBOX[3] - SOUTH_BBOX[1]) * H
    return x, y

plt.rcParams['font.sans-serif'] = ['DejaVu Sans']

# ==============================================================================
# VISUAL 1: SOUTH TENERIFE NIGHT LIGHTS (2025 + 2015->2025 CHANGE) - MOBILE PORTRAIT
# ==============================================================================
fig = plt.figure(figsize=(7.6, 10.6), dpi=180, facecolor='#080C12')
gs = GridSpec(2, 1, figure=fig, left=0.03, right=0.97, top=0.88, bottom=0.06, hspace=0.22)

fig.text(0.5, 0.955, 'SOUTH TENERIFE · NIGHTTIME LIGHTS (2015–2025)',
         color='#FFFFFF', fontsize=14.2, fontweight='bold', ha='center', va='center')
s_pct = 100.0 * (ts_data['South_Tenerife']['2025'] - ts_data['South_Tenerife']['2015']) / ts_data['South_Tenerife']['2015']
fig.text(0.5, 0.918, f'NOAA VIIRS DNB (Annual Median, ~460 m)  |  South Tenerife Total Radiance: {s_pct:+.1f}%',
         color='#9BB3CC', fontsize=9.6, ha='center', va='center')

# Subtle terrain backdrop (deep navy ocean, dark slate relief on land)
def make_backdrop():
    bg = np.zeros((H, W, 3), dtype=float)
    bg[~lnd] = np.array([0.035, 0.06, 0.11])
    # Dark shaded volcanic terrain
    t = 0.08 + 0.15 * hs_arr
    bg[lnd, 0] = t[lnd] * 0.95
    bg[lnd, 1] = t[lnd] * 1.00
    bg[lnd, 2] = t[lnd] * 1.12
    return bg

# Key reference towns in South Tenerife
towns = [
    ('Costa Adeje', -16.735, 28.088, -16.805, 28.065),
    ('Los Cristianos\n/ Arona', -16.715, 28.055, -16.795, 28.015),
    ('Las Chafiras\n/ Golf del Sur', -16.618, 28.040, -16.630, 28.005),
    ('San Isidro /\nTFS Airport', -16.555, 28.068, -16.515, 28.015),
    ('Puerto de\nGranadilla', -16.486, 28.122, -16.458, 28.082),
    ('Guía de Isora', -16.780, 28.210, -16.812, 28.228),
]

# --- TOP PANEL: 2025 NIGHTTIME RADIANCE ---
ax1 = fig.add_subplot(gs[0, 0])
ax1.imshow(make_backdrop())
# Night glow colormap (transparent below 1.5 nW -> deep amber -> gold -> white hot)
glow_cmap = LinearSegmentedColormap.from_list('viirs_glow', [
    (0.00, (0.00, 0.00, 0.00, 0.00)),
    (0.08, (0.35, 0.10, 0.05, 0.45)),
    (0.28, (0.85, 0.32, 0.05, 0.85)),
    (0.60, (1.00, 0.72, 0.12, 0.95)),
    (0.85, (1.00, 0.94, 0.55, 1.00)),
    (1.00, (1.00, 1.00, 0.98, 1.00)),
])
# Log-like stretch (sqrt/log1p) so suburban fringes & urban cores both show detail
r25_disp = np.log1p(np.maximum(r25 * lnd, 0))
vmax_r = np.log1p(65.0)
im1 = ax1.imshow(r25_disp, cmap=glow_cmap, vmin=np.log1p(0.8), vmax=vmax_r)
ax1.contour(lnd.astype(float), levels=[0.5], colors=['#3B5875'], linewidths=0.8)
ax1.set_title('2025 Nighttime Radiance (Active Urban & Tourist Footprint)', color='#FFE082', fontsize=11.0, fontweight='bold', loc='left', pad=6)
ax1.set_xticks([]); ax1.set_yticks([])
for sp in ax1.spines.values(): sp.set_edgecolor('#243447')

cbar1 = fig.colorbar(im1, ax=ax1, fraction=0.028, pad=0.015)
cbar1.set_ticks([np.log1p(1), np.log1p(5), np.log1p(15), np.log1p(40), np.log1p(65)])
cbar1.set_ticklabels(['1', '5', '15', '40', '65+'])
cbar1.set_label('nW/cm²/sr', color='#9BB3CC', fontsize=8)
cbar1.ax.tick_params(colors='#CBD9E8', labelsize=7.5)

for name, lon, lat, tlon, tlat in towns:
    px, py = ll_to_px(lon, lat)
    tx, ty = ll_to_px(tlon, tlat)
    ax1.scatter([px], [py], s=18, color='#FFFFFF', edgecolors='#080C12', linewidths=0.6, zorder=6)
    ax1.annotate(name, xy=(px, py), xytext=(tx, ty), color='#E8F1FA', fontsize=7.6, fontweight='bold',
                 ha='center', va='center',
                 bbox=dict(boxstyle='round,pad=0.22', facecolor='#0A111C', edgecolor='#3B536D', alpha=0.82, lw=0.7),
                 arrowprops=dict(arrowstyle='-', color='#8CA6C2', lw=0.8, shrinkA=1, shrinkB=3))

# --- BOTTOM PANEL: 10-YEAR CHANGE (2025 - 2015) ---
ax2 = fig.add_subplot(gs[1, 0])
ax2.imshow(make_backdrop())
# Diverging colormap: Cool cyan-blue (Dimmer / LED shielding) <-> Transparent neutral <-> Hot orange/magenta (New Light / Expansion)
div_cmap = LinearSegmentedColormap.from_list('viirs_div', [
    (0.00, (0.00, 0.72, 1.00, 0.95)),
    (0.28, (0.05, 0.35, 0.75, 0.65)),
    (0.45, (0.00, 0.00, 0.00, 0.00)),
    (0.55, (0.00, 0.00, 0.00, 0.00)),
    (0.72, (1.00, 0.55, 0.05, 0.80)),
    (0.88, (1.00, 0.18, 0.38, 0.95)),
    (1.00, (1.00, 0.92, 0.55, 1.00)),
])
# Symmetric signed log transform so +/- 2 to +/- 20 nW changes both show crisply!
s_delta = np.sign(delta) * np.log1p(np.abs(delta))
vlim = np.log1p(18.0)
im2 = ax2.imshow(s_delta, cmap=div_cmap, norm=TwoSlopeNorm(vmin=-vlim, vcenter=0, vmax=vlim))
ax2.contour(lnd.astype(float), levels=[0.5], colors=['#3B5875'], linewidths=0.8)
ax2.set_title('10-Year Radiance Change (2015 → 2025) · Warm = Growth · Blue = Dimmer', color='#FF8A65', fontsize=10.6, fontweight='bold', loc='left', pad=6)
ax2.set_xticks([]); ax2.set_yticks([])
for sp in ax2.spines.values(): sp.set_edgecolor('#243447')

cbar2 = fig.colorbar(im2, ax=ax2, fraction=0.028, pad=0.015)
ticks_raw = [-15, -5, -1, 0, 1, 5, 15]
cbar2.set_ticks([np.sign(t)*np.log1p(abs(t)) for t in ticks_raw])
cbar2.set_ticklabels(['-15', '-5', '-1', '0', '+1', '+5', '+15'])
cbar2.set_label('Δ nW/cm²/sr', color='#9BB3CC', fontsize=8)
cbar2.ax.tick_params(colors='#CBD9E8', labelsize=7.5)

for name, lon, lat, tlon, tlat in towns:
    px, py = ll_to_px(lon, lat)
    tx, ty = ll_to_px(tlon, tlat)
    ax2.scatter([px], [py], s=18, color='#FFFFFF', edgecolors='#080C12', linewidths=0.6, zorder=6)
    ax2.annotate(name, xy=(px, py), xytext=(tx, ty), color='#E8F1FA', fontsize=7.6, fontweight='bold',
                 ha='center', va='center',
                 bbox=dict(boxstyle='round,pad=0.22', facecolor='#0A111C', edgecolor='#3B536D', alpha=0.82, lw=0.7),
                 arrowprops=dict(arrowstyle='-', color='#8CA6C2', lw=0.8, shrinkA=1, shrinkB=3))

fig.text(0.5, 0.018, 'NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG (12-mo median, stray-light corrected) · Note: Ley del Cielo LED shielding dims some retrofitted cores',
         color='#7A93AD', fontsize=7.4, ha='center')

out_map_proj = os.path.join(OUT_DIR, 'south_tenerife_viirs_2015_2025_map.png')
out_map_art = os.path.join(ART_DIR, 'south_tenerife_viirs_2015_2025_map.png')
fig.savefig(out_map_proj, dpi=180, facecolor='#080C12')
shutil.copyfile(out_map_proj, out_map_art)
plt.close(fig)
print('Saved ->', out_map_proj)

# ==============================================================================
# VISUAL 2: 2015-2025 NIGHT LIGHTS TIME SERIES (SOUTH vs METRO NORTH)
# ==============================================================================
fig2, ax = plt.subplots(figsize=(7.2, 4.6), dpi=180, facecolor='#080C12')
ax.set_facecolor('#0F1724')

def idx100(z):
    vals = np.array([ts_data[z][str(y)] for y in years])
    return 100.0 * vals / vals[0]

series = [
    ('Granadilla_SanIsidro', 'Granadilla / San Isidro / Port', '#FF2E7A', 2.6, 'o'),
    ('Arona_Chafiras',       'Arona / Las Chafiras / Los Cristianos', '#FF9100', 2.4, 's'),
    ('Adeje_Costa',          'Costa Adeje / El Madroñal', '#FFD54F', 2.2, '^'),
    ('South_Tenerife',       'ALL South Tenerife', '#FFFFFF', 2.8, 'D'),
    ('Metro_North',          'Metro North (Santa Cruz–La Laguna)', '#4FC3F7', 2.0, 'o'),
]

for key, lbl, col, lw, mk in series:
    yvals = idx100(key)
    ls = '--' if key == 'Metro_North' else '-'
    ax.plot(years, yvals, color=col, lw=lw, ls=ls, marker=mk, markersize=4.8, label=f'{lbl} ({yvals[-1]-100:+.0f}%)')

ax.axhline(100, color='#455A73', lw=1.0, ls=':', zorder=0)
ax.axvspan(2019.7, 2021.3, color='#263850', alpha=0.35, zorder=0)
ax.text(2020.5, ax.get_ylim()[0] + 3, 'COVID-19\ntourism dip', color='#8FA8C2', fontsize=7.8, ha='center', va='bottom')

ax.set_title('TENERIFE NIGHTTIME RADIANCE TREND (2015 = 100)', color='#FFFFFF', fontsize=12.0, fontweight='bold', loc='left', pad=14)
ax.text(0.0, 1.015, 'NOAA VIIRS Sum-of-Lights · Annual median per zone (excludes ocean & clouds)', transform=ax.transAxes, color='#8EA6BF', fontsize=8.3)
ax.set_xticks(years)
ax.set_xticklabels([str(y) for y in years], color='#CBD9E8', fontsize=8.5)
ax.tick_params(axis='y', colors='#CBD9E8', labelsize=8.5)
ax.set_ylabel('Index (2015 = 100)', color='#9BB3CC', fontsize=9)
ax.grid(color='#1C2B3D', lw=0.7)
for sp in ax.spines.values(): sp.set_edgecolor('#243447')

ax.legend(loc='upper left', frameon=True, facecolor='#0A111C', edgecolor='#2A3F57', fontsize=8.0, labelcolor='#EBF2FA')
fig2.subplots_adjust(left=0.10, right=0.97, top=0.84, bottom=0.12)

out_ts_proj = os.path.join(OUT_DIR, 'south_tenerife_viirs_trend_2015_2025.png')
out_ts_art = os.path.join(ART_DIR, 'south_tenerife_viirs_trend_2015_2025.png')
fig2.savefig(out_ts_proj, dpi=180, facecolor='#080C12')
shutil.copyfile(out_ts_proj, out_ts_art)
plt.close(fig2)
print('Saved ->', out_ts_proj)
print(f'All done in {time.time()-t0:.1f}s!')
