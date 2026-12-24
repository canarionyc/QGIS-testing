import os
import json
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.gridspec import GridSpec

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\viirs_nightlights'
ART_DIR = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314'
SOUTH_BBOX = [-16.86, 27.99, -16.43, 28.25]

d = np.load(os.path.join(OUT_DIR, '_south_arrays.npz'))
cls_s = d['cls']
lnd = cls_s > 0
urb_mask = (cls_s == 2) | (cls_s == 3)
r15 = np.where(lnd & np.isfinite(d['r15']), np.maximum(d['r15'], 0.0), 0.0)
r25 = np.where(lnd & np.isfinite(d['r25']), np.maximum(d['r25'], 0.0), 0.0)
delta = np.where(lnd & np.isfinite(d['delta']), d['delta'], 0.0)

with open(os.path.join(OUT_DIR, 'viirs_timeseries_2015_2025.json')) as f:
    ts_data = json.load(f)

H, W = r25.shape
def ll_to_px(lon, lat):
    x = (lon - SOUTH_BBOX[0]) / (SOUTH_BBOX[2] - SOUTH_BBOX[0]) * W
    y = (SOUTH_BBOX[3] - lat) / (SOUTH_BBOX[3] - SOUTH_BBOX[1]) * H
    return x, y

plt.rcParams['font.sans-serif'] = ['DejaVu Sans']

fig = plt.figure(figsize=(8.0, 10.8), dpi=180, facecolor='#080C12')
gs = GridSpec(2, 1, figure=fig, left=0.03, right=0.86, top=0.885, bottom=0.055, hspace=0.19)

fig.text(0.45, 0.955, 'SOUTH TENERIFE · NIGHTTIME LIGHTS (2015–2025)', color='#FFFFFF', fontsize=14.2, fontweight='bold', ha='center', va='center')
s_pct = 100.0 * (ts_data['South_Tenerife']['2025'] - ts_data['South_Tenerife']['2015']) / ts_data['South_Tenerife']['2015']
fig.text(0.45, 0.918, f'NOAA VIIRS DNB (Annual Median, ~460 m)  |  South Tenerife Total Radiance: {s_pct:+.1f}%', color='#9BB3CC', fontsize=9.6, ha='center', va='center')

def make_backdrop():
    bg = np.zeros((H, W, 3), dtype=float)
    bg[~lnd] = np.array([0.035, 0.065, 0.12])
    bg[lnd] = np.array([0.11, 0.13, 0.16])
    bg[urb_mask] = np.array([0.17, 0.21, 0.27])
    return bg

towns = [
    ('Guía de Isora', -16.780, 28.210, -16.815, 28.228),
    ('Costa Adeje', -16.735, 28.088, -16.815, 28.095),
    ('Los Cristianos\n/ Arona', -16.715, 28.055, -16.800, 28.020),
    ('Las Chafiras /\nGolf del Sur', -16.618, 28.040, -16.630, 28.006),
    ('San Isidro /\nTFS Airport', -16.555, 28.068, -16.505, 28.018),
    ('Puerto de\nGranadilla', -16.486, 28.122, -16.458, 28.082),
]

ax1 = fig.add_subplot(gs[0, 0])
ax1.imshow(make_backdrop())
glow_cmap = LinearSegmentedColormap.from_list('viirs_glow', [
    (0.00, (0.00, 0.00, 0.00, 0.00)),
    (0.10, (0.45, 0.12, 0.05, 0.55)),
    (0.32, (0.90, 0.36, 0.05, 0.88)),
    (0.62, (1.00, 0.74, 0.14, 0.96)),
    (0.86, (1.00, 0.94, 0.58, 1.00)),
    (1.00, (1.00, 1.00, 0.98, 1.00)),
])
im1 = ax1.imshow(np.log1p(r25), cmap=glow_cmap, vmin=np.log1p(0.6), vmax=np.log1p(65.0))
ax1.contour(lnd.astype(float), levels=[0.5], colors=['#4E7091'], linewidths=0.9)
ax1.set_title('2025 Nighttime Radiance (Active Urban & Tourist Footprint)', color='#FFE082', fontsize=11.0, fontweight='bold', loc='left', pad=6)
ax1.set_xticks([]); ax1.set_yticks([])
for sp in ax1.spines.values(): sp.set_edgecolor('#243447')

cax1 = fig.add_axes([0.875, 0.515, 0.022, 0.37])
cbar1 = fig.colorbar(im1, cax=cax1)
cbar1.set_ticks([np.log1p(1), np.log1p(5), np.log1p(15), np.log1p(40), np.log1p(65)])
cbar1.set_ticklabels(['1', '5', '15', '40', '65+'])
cbar1.set_label('nW/cm²/sr', color='#9BB3CC', fontsize=8.2)
cbar1.ax.tick_params(colors='#CBD9E8', labelsize=8.0)

for name, lon, lat, tlon, tlat in towns:
    px, py = ll_to_px(lon, lat); tx, ty = ll_to_px(tlon, tlat)
    ax1.scatter([px], [py], s=20, color='#FFFFFF', edgecolors='#080C12', linewidths=0.7, zorder=6)
    ax1.annotate(name, xy=(px, py), xytext=(tx, ty), color='#F0F6FC', fontsize=7.8, fontweight='bold', ha='center', va='center',
                 bbox=dict(boxstyle='round,pad=0.24', facecolor='#0A111C', edgecolor='#3B536D', alpha=0.88, lw=0.8),
                 arrowprops=dict(arrowstyle='-', color='#8CA6C2', lw=0.9, shrinkA=1, shrinkB=3))

ax2 = fig.add_subplot(gs[1, 0])
ax2.imshow(make_backdrop())
div_cmap = LinearSegmentedColormap.from_list('viirs_div', [
    (0.00, (0.00, 0.78, 1.00, 0.96)),
    (0.26, (0.08, 0.42, 0.85, 0.75)),
    (0.45, (0.00, 0.00, 0.00, 0.00)),
    (0.55, (0.00, 0.00, 0.00, 0.00)),
    (0.72, (1.00, 0.56, 0.05, 0.85)),
    (0.88, (1.00, 0.16, 0.40, 0.96)),
    (1.00, (1.00, 0.95, 0.58, 1.00)),
])
s_delta = np.sign(delta) * np.log1p(np.abs(delta))
vlim = np.log1p(18.0)
im2 = ax2.imshow(s_delta, cmap=div_cmap, norm=TwoSlopeNorm(vmin=-vlim, vcenter=0, vmax=vlim))
ax2.contour(lnd.astype(float), levels=[0.5], colors=['#4E7091'], linewidths=0.9)
ax2.set_title('10-Year Radiance Change (2015 → 2025) · Warm = Growth · Blue = Dimmer', color='#FF8A65', fontsize=10.5, fontweight='bold', loc='left', pad=6)
ax2.set_xticks([]); ax2.set_yticks([])
for sp in ax2.spines.values(): sp.set_edgecolor('#243447')

cax2 = fig.add_axes([0.875, 0.055, 0.022, 0.37])
cbar2 = fig.colorbar(im2, cax=cax2)
ticks_raw = [-15, -5, -1, 0, 1, 5, 15]
cbar2.set_ticks([np.sign(t)*np.log1p(abs(t)) for t in ticks_raw])
cbar2.set_ticklabels(['-15', '-5', '-1', '0', '+1', '+5', '+15'])
cbar2.set_label('Δ nW/cm²/sr', color='#9BB3CC', fontsize=8.2)
cbar2.ax.tick_params(colors='#CBD9E8', labelsize=8.0)

for name, lon, lat, tlon, tlat in towns:
    px, py = ll_to_px(lon, lat); tx, ty = ll_to_px(tlon, tlat)
    ax2.scatter([px], [py], s=20, color='#FFFFFF', edgecolors='#080C12', linewidths=0.7, zorder=6)
    ax2.annotate(name, xy=(px, py), xytext=(tx, ty), color='#F0F6FC', fontsize=7.8, fontweight='bold', ha='center', va='center',
                 bbox=dict(boxstyle='round,pad=0.24', facecolor='#0A111C', edgecolor='#3B536D', alpha=0.88, lw=0.8),
                 arrowprops=dict(arrowstyle='-', color='#8CA6C2', lw=0.9, shrinkA=1, shrinkB=3))

fig.text(0.45, 0.017, 'NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG (12-mo median) · Greenhouses/solar stay dark · Blue = Ley del Cielo LED shielding', color='#7A93AD', fontsize=7.3, ha='center')

out_map_proj = os.path.join(OUT_DIR, 'south_tenerife_viirs_2015_2025_map.png')
out_map_art = os.path.join(ART_DIR, 'south_tenerife_viirs_2015_2025_map.png')
fig.savefig(out_map_proj, dpi=180, facecolor='#080C12')
shutil.copyfile(out_map_proj, out_map_art)
plt.close(fig)

years = list(range(2015, 2026))
fig2, ax = plt.subplots(figsize=(7.2, 4.7), dpi=180, facecolor='#080C12')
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

ax.set_ylim(78, 144)
ax.axhline(100, color='#455A73', lw=1.0, ls=':', zorder=0)
ax.axvspan(2019.7, 2021.3, color='#263850', alpha=0.35, zorder=0)
ax.text(2020.5, 80.5, 'COVID-19\ntourism dip', color='#8FA8C2', fontsize=7.8, ha='center', va='bottom')
ax.set_title('TENERIFE NIGHTTIME RADIANCE TREND (2015 = 100)', color='#FFFFFF', fontsize=12.0, fontweight='bold', loc='left', pad=14)
ax.text(0.0, 1.015, 'NOAA VIIRS Sum-of-Lights · Annual median per zone (South overtook Metro North!)', transform=ax.transAxes, color='#8EA6BF', fontsize=8.3)
ax.set_xticks(years); ax.set_xticklabels([str(y) for y in years], color='#CBD9E8', fontsize=8.5)
ax.tick_params(axis='y', colors='#CBD9E8', labelsize=8.5)
ax.set_ylabel('Index (2015 = 100)', color='#9BB3CC', fontsize=9)
ax.grid(color='#1C2B3D', lw=0.7)
for sp in ax.spines.values(): sp.set_edgecolor('#243447')
ax.legend(loc='upper left', frameon=True, facecolor='#0A111C', edgecolor='#2A3F57', fontsize=7.9, labelcolor='#EBF2FA')
fig2.subplots_adjust(left=0.10, right=0.97, top=0.84, bottom=0.12)

out_ts_proj = os.path.join(OUT_DIR, 'south_tenerife_viirs_trend_2015_2025.png')
out_ts_art = os.path.join(ART_DIR, 'south_tenerife_viirs_trend_2015_2025.png')
fig2.savefig(out_ts_proj, dpi=180, facecolor='#080C12')
shutil.copyfile(out_ts_proj, out_ts_art)
plt.close(fig2)

os.remove(os.path.join(OUT_DIR, '_south_arrays.npz'))
print('BOTH PNGs rendered cleanly!')
