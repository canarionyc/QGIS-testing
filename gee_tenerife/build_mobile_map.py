import ee
import json
import time
import shutil
import requests
import numpy as np
from PIL import Image
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec

def binary_dilation_np(mask):
    p = np.pad(mask, 1, mode='constant', constant_values=False)
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out

t0 = time.time()
ee.Initialize(project='gee-test-518516')

with open(r'c:\dev\QGIS-testing\gee_tenerife\centroids.json') as f:
    centroids = {int(k): v for k, v in json.load(f).items()}

with open(r'c:\dev\QGIS-testing\gee_tenerife\island_summary.json') as f:
    summary = json.load(f)

BBOX = summary['bbox']
band_names = [f'A{i:02d}' for i in range(64)]

emb_col = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL')
wc = ee.ImageCollection('ESA/WorldCover/v200').first()

def dot_vec(img, vec):
    c = ee.Image.constant(vec).rename(band_names).toFloat()
    return img.multiply(c).reduce(ee.Reducer.sum())

rural_classes = [10, 20, 30, 40, 60]

def urban_margin(img):
    sim_u = dot_vec(img, centroids[50])
    sim_r_max = ee.Image.cat([dot_vec(img, centroids[c]) for c in rural_classes]).reduce(ee.Reducer.max())
    return sim_u.subtract(sim_r_max)

def fetch_hotspot(name, lon, lat, half_deg_lon=0.022, half_deg_lat=0.019, dim='420x420'):
    cache_17 = rf'c:\dev\QGIS-testing\gee_tenerife\{name}_17.png'
    cache_25 = rf'c:\dev\QGIS-testing\gee_tenerife\{name}_25.png'
    cache_m = rf'c:\dev\QGIS-testing\gee_tenerife\{name}_mask.png'
    import os
    if os.path.exists(cache_17) and os.path.exists(cache_25) and os.path.exists(cache_m):
        return (
            np.array(Image.open(cache_17).convert('RGB')),
            np.array(Image.open(cache_25).convert('RGB')),
            np.array(Image.open(cache_m).convert('RGB'))
        )
    reg = ee.Geometry.Rectangle([lon - half_deg_lon, lat - half_deg_lat, lon + half_deg_lon, lat + half_deg_lat])
    e17 = emb_col.filterBounds(reg).filterDate('2017-01-01', '2018-01-01').mosaic().select(band_names).toFloat()
    e25 = emb_col.filterBounds(reg).filterDate('2025-01-01', '2026-01-01').mosaic().select(band_names).toFloat()
    land = wc.clip(reg).neq(80)

    m17 = urban_margin(e17).updateMask(land)
    m25 = urban_margin(e25).updateMask(land)
    chg = ee.Image(1).subtract(e17.multiply(e25).reduce(ee.Reducer.sum())).updateMask(land)

    exp = m17.lt(-0.02).And(m25.gt(0.02)).And(chg.gt(0.10)).unmask(0)
    urb17 = m17.gt(0.0).unmask(0)

    mask_img = ee.Image.cat([exp.multiply(255).uint8(), urb17.multiply(255).uint8(), land.unmask(0).multiply(255).uint8()])
    u_mask = mask_img.getThumbURL({'region': reg, 'dimensions': dim, 'format': 'png', 'crs': 'EPSG:4326', 'min': 0, 'max': 255})

    s2_17 = (
        ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
        .filterBounds(reg)
        .filterDate('2017-01-01', '2017-12-31')
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
        .median()
    )
    s2_25 = (
        ee.ImageCollection('COPERNICUS/S2_HARMONIZED')
        .filterBounds(reg)
        .filterDate('2025-01-01', '2025-12-31')
        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
        .median()
    )

    vis_s2 = {'bands': ['B4', 'B3', 'B2'], 'min': 300, 'max': 2800, 'gamma': 1.25, 'region': reg, 'dimensions': dim, 'format': 'png', 'crs': 'EPSG:4326'}
    u_17 = s2_17.getThumbURL(vis_s2)
    u_25 = s2_25.getThumbURL(vis_s2)

    b_mask = requests.get(u_mask, timeout=90).content
    b_17 = requests.get(u_17, timeout=90).content
    b_25 = requests.get(u_25, timeout=90).content
    open(cache_m, 'wb').write(b_mask)
    open(cache_17, 'wb').write(b_17)
    open(cache_25, 'wb').write(b_25)
    return (
        np.array(Image.open(BytesIO(b_17)).convert('RGB')),
        np.array(Image.open(BytesIO(b_25)).convert('RGB')),
        np.array(Image.open(BytesIO(b_mask)).convert('RGB'))
    )

print(f'Fetching Hotspot A (San Isidro / Granadilla Sur)... ({time.time()-t0:.1f}s)')
a_17, a_25, a_mask = fetch_hotspot('hotspot_a', -16.5458, 28.0634)
print(f'Fetching Hotspot B (Las Chafiras / Guaza / Arona)... ({time.time()-t0:.1f}s)')
b_17, b_25, b_mask = fetch_hotspot('hotspot_b', -16.6620, 28.0473)
print(f'All zooms downloaded ({time.time()-t0:.1f}s). Rendering mobile figure...')

# Load island basemap and mask
s2_isl = np.array(Image.open(r'c:\dev\QGIS-testing\gee_tenerife\island_s2_2025.png').convert('RGB')).astype(float) / 255.0
mask_isl_img = Image.open(r'c:\dev\QGIS-testing\gee_tenerife\island_mask.png').convert('RGB').resize((s2_isl.shape[1], s2_isl.shape[0]), Image.NEAREST)
mask_isl = np.array(mask_isl_img)

exp_isl = mask_isl[:, :, 0] > 127
urb_isl = mask_isl[:, :, 1] > 127
land_isl = mask_isl[:, :, 2] > 127

# Build darkened island composite so urban layers glow crisply on OLED phone screens
bg = s2_isl.copy()
bg[~land_isl] = np.array([0.05, 0.09, 0.15])  # deep ocean navy
bg[land_isl] = bg[land_isl] * 0.58            # dim land basemap for high contrast

# Layer 1: Existing urban (2017) in cool sky-blue
urban_col = np.array([0.35, 0.72, 0.98])
bg[urb_isl] = bg[urb_isl] * 0.38 + urban_col * 0.62

# Layer 2: New Rural -> Urban (2017-2025) with 2px halo so clusters pop clearly at island scale
exp_halo = binary_dilation_np(binary_dilation_np(exp_isl)) & land_isl
halo_col = np.array([1.0, 0.48, 0.05])   # warm orange glow
core_col = np.array([1.0, 0.12, 0.48])   # vivid hot magenta-red
bg[exp_halo] = bg[exp_halo] * 0.25 + halo_col * 0.75
bg[binary_dilation_np(exp_isl) & land_isl] = core_col

def overlay_expansion(s2_arr, m_arr):
    out = s2_arr.astype(float) / 255.0
    exp_m = m_arr[:, :, 0] > 127
    halo = binary_dilation_np(exp_m) & (~exp_m)
    # Subtle highlight + crisp hot magenta core
    out[halo] = out[halo] * 0.35 + np.array([1.0, 0.55, 0.0]) * 0.65
    out[exp_m] = out[exp_m] * 0.25 + np.array([1.0, 0.12, 0.45]) * 0.75
    return np.clip(out, 0, 1)

a_25_ov = overlay_expansion(a_25, a_mask)
b_25_ov = overlay_expansion(b_25, b_mask)

# Helper to convert lon/lat to island pixel coords
H, W, _ = bg.shape
def ll_to_px(lon, lat):
    x = (lon - BBOX[0]) / (BBOX[2] - BBOX[0]) * W
    y = (BBOX[3] - lat) / (BBOX[3] - BBOX[1]) * H
    return x, y

# Mobile-portrait layout (Galaxy S22 friendly: 7.2 x 11.4 inches @ 150 dpi = 1080 x 1710 px)
plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
fig = plt.figure(figsize=(7.2, 11.4), dpi=150, facecolor='#0B1018')
gs = GridSpec(4, 2, figure=fig, height_ratios=[0.42, 2.25, 1.35, 1.35], hspace=0.22, wspace=0.06,
              left=0.03, right=0.97, top=0.97, bottom=0.04)

# Header
ax_hdr = fig.add_subplot(gs[0, :])
ax_hdr.set_facecolor('#0B1018')
ax_hdr.axis('off')
ax_hdr.text(0.5, 0.72, 'TENERIFE · RURAL → URBAN EXPANSION (2017–2025)',
            color='#FFFFFF', fontsize=13.5, fontweight='bold', ha='center', va='center')
ax_hdr.text(0.5, 0.22, f"Google 64-D Satellite Embeddings (10 m)  |  ~{summary['expansion_ha']:.0f} ha high-confidence new built-up",
            color='#9BB3CC', fontsize=9.2, ha='center', va='center')

# Top Island Overview
ax_isl = fig.add_subplot(gs[1, :])
ax_isl.imshow(bg)
ax_isl.set_facecolor('#0D1726')
for sp in ax_isl.spines.values():
    sp.set_edgecolor('#243447')
    sp.set_linewidth(1.2)
ax_isl.set_xticks([])
ax_isl.set_yticks([])

# Annotate key hotspots cleanly in the ocean (zero overlap with land!)
callouts = [
    ('A', 'A  San Isidro / Granadilla\n     +41 ha', -16.5458, 28.0634, -16.33, 28.04),
    ('B', 'B  Arona / Las Chafiras\n     +21 ha',     -16.6620, 28.0473, -16.83, 28.06),
    ('C', 'C  Puerto Granadilla\n     +19 ha',       -16.4863, 28.1232, -16.26, 28.15),
    ('D', 'D  La Laguna / Metro\n     +17 ha',       -16.3396, 28.4768, -16.22, 28.36),
]

for code, label, lon, lat, tlon, tlat in callouts:
    px, py = ll_to_px(lon, lat)
    tx, ty = ll_to_px(tlon, tlat)
    # Draw zoom box for A and B
    if code in ('A', 'B'):
        x0, y0 = ll_to_px(lon - 0.022, lat + 0.019)
        x1, y1 = ll_to_px(lon + 0.022, lat - 0.019)
        rect = patches.Rectangle((x0, y0), x1 - x0, y1 - y0, linewidth=1.6, edgecolor='#FFD54F', facecolor='none')
        ax_isl.add_patch(rect)
    else:
        ax_isl.scatter([px], [py], s=42, facecolors='none', edgecolors='#FFD54F', linewidths=1.4, zorder=5)

    ax_isl.annotate(
        label,
        xy=(px, py), xytext=(tx, ty),
        color='#F4F8FC', fontsize=8.0, fontweight='bold',
        ha='center', va='center',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#101B29', edgecolor='#FFD54F' if code in ('A', 'B') else '#4A6580', alpha=0.92, lw=1.0),
        arrowprops=dict(arrowstyle='-', color='#FFD54F' if code in ('A', 'B') else '#7890A8', lw=1.1, shrinkA=2, shrinkB=4)
    )

# Compact legend inside top-left ocean of island map
leg_handles = [
    patches.Patch(facecolor='#FF267A', edgecolor='#FF730D', label='New Rural → Urban (2017–2025)'),
    patches.Patch(facecolor='#59B8FA', edgecolor='none', label='Existing Urban (2017)'),
]
leg = ax_isl.legend(handles=leg_handles, loc='upper left', frameon=True, facecolor='#0E1724',
                    edgecolor='#2E435A', fontsize=8.3, labelcolor='#EBF2FA', borderpad=0.5)

# Zoom Panel A: 2017 vs 2025 + Overlay
ax_a1 = fig.add_subplot(gs[2, 0])
ax_a1.imshow(a_17)
ax_a1.set_title('A · San Isidro / Granadilla (2017)', color='#DCE8F5', fontsize=9.2, fontweight='bold', pad=5)
ax_a1.set_xticks([]); ax_a1.set_yticks([])
for sp in ax_a1.spines.values(): sp.set_edgecolor('#3B516B')

ax_a2 = fig.add_subplot(gs[2, 1])
ax_a2.imshow(a_25_ov)
ax_a2.set_title('A · 2025 + 64-D Expansion (10 m)', color='#FF79A8', fontsize=9.2, fontweight='bold', pad=5)
ax_a2.set_xticks([]); ax_a2.set_yticks([])
for sp in ax_a2.spines.values(): sp.set_edgecolor('#FF3D7F'); sp.set_linewidth(1.4)

# Zoom Panel B: 2017 vs 2025 + Overlay
ax_b1 = fig.add_subplot(gs[3, 0])
ax_b1.imshow(b_17)
ax_b1.set_title('B · Arona / Las Chafiras (2017)', color='#DCE8F5', fontsize=9.2, fontweight='bold', pad=5)
ax_b1.set_xticks([]); ax_b1.set_yticks([])
for sp in ax_b1.spines.values(): sp.set_edgecolor('#3B516B')

ax_b2 = fig.add_subplot(gs[3, 1])
ax_b2.imshow(b_25_ov)
ax_b2.set_title('B · 2025 + 64-D Expansion (10 m)', color='#FF79A8', fontsize=9.2, fontweight='bold', pad=5)
ax_b2.set_xticks([]); ax_b2.set_yticks([])
for sp in ax_b2.spines.values(): sp.set_edgecolor('#FF3D7F'); sp.set_linewidth(1.4)

# Subtle footer
fig.text(0.5, 0.012, 'Data: GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL (2017 vs 2025) · ESA WorldCover v200 centroids · Sentinel-2 RGB · 2023 wildfire excluded',
         color='#7A93AD', fontsize=7.2, ha='center')

out_proj = r'c:\dev\QGIS-testing\gee_tenerife\tenerife_urban_expansion_2017_2025.png'
out_art = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314\tenerife_urban_expansion_2017_2025.png'
fig.savefig(out_proj, dpi=150, facecolor='#0B1018')
shutil.copyfile(out_proj, out_art)
plt.close(fig)
print(f'Done in {time.time()-t0:.1f}s -> {out_proj}')
