import os
import json
import shutil
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec

SRC_CACHE = r'c:\dev\QGIS-testing\gee_tenerife'
OUT_DIR = r'C:\dev\QGIS-testing\gee-testing'
ART_DIR = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314'

with open(os.path.join(OUT_DIR, 'island_summary.json')) as f:
    summary = json.load(f)
BBOX = summary['bbox']

def binary_dilation_np(mask):
    p = np.pad(mask, 1, mode='constant', constant_values=False)
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out

def stretch_pair(img17, img25):
    # Shared 2nd-98th percentile stretch across 2017 & 2025 so brightness/contrast are matched
    f17 = img17.astype(float)
    f25 = img25.astype(float)
    both = np.concatenate([f17.reshape(-1, 3), f25.reshape(-1, 3)], axis=0)
    lo = np.percentile(both, 2, axis=0)
    hi = np.percentile(both, 98.5, axis=0)
    s17 = np.clip((f17 - lo) / np.maximum(hi - lo, 1.0), 0, 1)
    s25 = np.clip((f25 - lo) / np.maximum(hi - lo, 1.0), 0, 1)
    return s17, s25

# Load island basemap & mask
s2_isl = np.array(Image.open(os.path.join(SRC_CACHE, 'island_s2_2025.png')).convert('RGB')).astype(float) / 255.0
mask_isl = np.array(
    Image.open(os.path.join(SRC_CACHE, 'island_mask.png')).convert('RGB')
    .resize((s2_isl.shape[1], s2_isl.shape[0]), Image.NEAREST)
)
exp_isl = mask_isl[:, :, 0] > 127
urb_isl = mask_isl[:, :, 1] > 127
land_isl = mask_isl[:, :, 2] > 127

# Build dark high-contrast island overview
bg = s2_isl.copy()
bg[~land_isl] = np.array([0.05, 0.09, 0.15])
bg[land_isl] = bg[land_isl] * 0.58

urban_col = np.array([0.35, 0.72, 0.98])
bg[urb_isl] = bg[urb_isl] * 0.38 + urban_col * 0.62

exp_halo = binary_dilation_np(binary_dilation_np(exp_isl)) & land_isl
bg[exp_halo] = bg[exp_halo] * 0.25 + np.array([1.0, 0.48, 0.05]) * 0.75
bg[binary_dilation_np(exp_isl) & land_isl] = np.array([1.0, 0.12, 0.48])

H, W, _ = bg.shape
def ll_to_px(lon, lat):
    x = (lon - BBOX[0]) / (BBOX[2] - BBOX[0]) * W
    y = (BBOX[3] - lat) / (BBOX[3] - BBOX[1]) * H
    return x, y

plt.rcParams['font.sans-serif'] = ['DejaVu Sans']

# ==============================================================================
# IMAGE 1: FULL-ISLAND OVERVIEW
# ==============================================================================
fig1 = plt.figure(figsize=(8.0, 7.6), dpi=180, facecolor='#0B1018')
ax = fig1.add_axes([0.03, 0.06, 0.94, 0.81])
ax.imshow(bg)
ax.set_facecolor('#0D1726')
ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values():
    sp.set_edgecolor('#243447')
    sp.set_linewidth(1.2)

fig1.text(0.5, 0.945, 'TENERIFE · RURAL → URBAN EXPANSION (2017–2025)',
          color='#FFFFFF', fontsize=14.5, fontweight='bold', ha='center', va='center')
fig1.text(0.5, 0.900, 'Google 64-D Satellite Embeddings (10 m)  |  397 ha new built-up (1,146 patches ≥ 400 m²)',
          color='#9BB3CC', fontsize=9.8, ha='center', va='center')

callouts = [
    ('A', 'A  San Isidro / Granadilla\n     +41 ha', -16.5458, 28.0634, -16.32, 28.04),
    ('B', 'B  Arona / Las Chafiras\n     +21 ha',     -16.6620, 28.0473, -16.83, 28.06),
    ('C', 'C  Puerto Granadilla\n     +19 ha',       -16.4863, 28.1232, -16.25, 28.15),
    ('D', 'D  La Laguna / Metro\n     +17 ha',       -16.3396, 28.4768, -16.22, 28.36),
]

for code, label, lon, lat, tlon, tlat in callouts:
    px, py = ll_to_px(lon, lat)
    tx, ty = ll_to_px(tlon, tlat)
    if code in ('A', 'B'):
        x0, y0 = ll_to_px(lon - 0.022, lat + 0.019)
        x1, y1 = ll_to_px(lon + 0.022, lat - 0.019)
        rect = patches.Rectangle((x0, y0), x1 - x0, y1 - y0, linewidth=1.8, edgecolor='#FFD54F', facecolor='none')
        ax.add_patch(rect)
    else:
        ax.scatter([px], [py], s=48, facecolors='none', edgecolors='#FFD54F', linewidths=1.5, zorder=5)

    ax.annotate(
        label, xy=(px, py), xytext=(tx, ty),
        color='#F4F8FC', fontsize=8.8, fontweight='bold', ha='center', va='center',
        bbox=dict(boxstyle='round,pad=0.32', facecolor='#101B29',
                  edgecolor='#FFD54F' if code in ('A', 'B') else '#4A6580', alpha=0.93, lw=1.1),
        arrowprops=dict(arrowstyle='-', color='#FFD54F' if code in ('A', 'B') else '#7890A8', lw=1.2, shrinkA=2, shrinkB=4)
    )

leg_handles = [
    patches.Patch(facecolor='#FF267A', edgecolor='#FF730D', label='New Rural → Urban (2017–2025)'),
    patches.Patch(facecolor='#59B8FA', edgecolor='none', label='Existing Urban (2017)'),
]
ax.legend(handles=leg_handles, loc='upper left', frameon=True, facecolor='#0E1724',
          edgecolor='#2E435A', fontsize=9.0, labelcolor='#EBF2FA', borderpad=0.55)

fig1.text(0.5, 0.022, 'Data: GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL (2017 vs 2025) · ESA WorldCover v200 centroids · Sentinel-2 RGB · 2023 wildfire excluded',
          color='#7A93AD', fontsize=7.6, ha='center')

out1_proj = os.path.join(OUT_DIR, 'tenerife_urban_expansion_island_2017_2025.png')
out1_art = os.path.join(ART_DIR, 'tenerife_urban_expansion_island_2017_2025.png')
fig1.savefig(out1_proj, dpi=180, facecolor='#0B1018')
shutil.copyfile(out1_proj, out1_art)
plt.close(fig1)
print('Saved Island PNG ->', out1_proj)

# ==============================================================================
# IMAGE 2: HIGH-RES BEFORE / AFTER DETAILS WITH OUTLINE-ONLY OVERLAY (NO FILL!)
# ==============================================================================
a_17_raw = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_a_17.png')).convert('RGB'))
a_25_raw = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_a_25.png')).convert('RGB'))
a_mask = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_a_mask.png')).convert('RGB'))

b_17_raw = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_b_17.png')).convert('RGB'))
b_25_raw = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_b_25.png')).convert('RGB'))
b_mask = np.array(Image.open(os.path.join(SRC_CACHE, 'hotspot_b_mask.png')).convert('RGB'))

a_17, a_25 = stretch_pair(a_17_raw, a_25_raw)
b_17, b_25 = stretch_pair(b_17_raw, b_25_raw)

a_exp = (a_mask[:, :, 0] > 127).astype(float)
b_exp = (b_mask[:, :, 0] > 127).astype(float)

# Clean large 2x2 figure (10 x 10.6 in @ 200 dpi = 2000 x 2120 px -> super crisp when zooming on phone!)
fig2 = plt.figure(figsize=(10.0, 10.7), dpi=200, facecolor='#0B1018')
gs2 = GridSpec(2, 2, figure=fig2, left=0.025, right=0.975, top=0.885, bottom=0.045, wspace=0.045, hspace=0.14)

fig2.text(0.5, 0.958, 'TENERIFE EXPANSION HOTSPOTS · BEFORE (2017) vs AFTER (2025)',
          color='#FFFFFF', fontsize=15.0, fontweight='bold', ha='center', va='center')
fig2.text(0.5, 0.922, 'Sentinel-2 True Color (10 m) · Outline-only 64-D rural → urban boundary (unobstructed interior)',
          color='#9BB3CC', fontsize=10.2, ha='center', va='center')

def add_scalebar(ax, img_w, km_width=4.3):
    # 1 km scale bar in bottom-left corner
    bar_px = img_w * (1.0 / km_width)
    x0, y0 = img_w * 0.04, img_w * 0.93
    ax.plot([x0, x0 + bar_px], [y0, y0], color='#000000', lw=4.2, solid_capstyle='butt', zorder=9)
    ax.plot([x0, x0 + bar_px], [y0, y0], color='#FFFFFF', lw=2.2, solid_capstyle='butt', zorder=10)
    ax.text(x0 + bar_px / 2.0, y0 - img_w * 0.022, '1 km', color='#FFFFFF', fontsize=8.5, fontweight='bold',
            ha='center', va='bottom',
            bbox=dict(boxstyle='round,pad=0.15', facecolor='#0B1018', edgecolor='none', alpha=0.65), zorder=11)

def draw_detail(ax, img, title, title_col, border_col, exp_mask=None):
    ax.imshow(img, interpolation='nearest')
    if exp_mask is not None:
        # Crisp double-cased vector outline (black halo + vivid cyan/magenta outline) -> 0% fill inside!
        ax.contour(exp_mask, levels=[0.5], colors=['#000000'], linewidths=2.2, zorder=6)
        ax.contour(exp_mask, levels=[0.5], colors=['#FF2E7A'], linewidths=1.25, zorder=7)
    ax.set_title(title, color=title_col, fontsize=11.5, fontweight='bold', pad=7)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(border_col)
        sp.set_linewidth(1.5)
    add_scalebar(ax, img.shape[1])

draw_detail(fig2.add_subplot(gs2[0, 0]), a_17, 'A · San Isidro / Granadilla (2017)', '#E2ECF7', '#3B516B')
draw_detail(fig2.add_subplot(gs2[0, 1]), a_25, 'A · 2025 + 64-D Expansion Outline', '#FF79A8', '#FF2E7A', exp_mask=a_exp)

draw_detail(fig2.add_subplot(gs2[1, 0]), b_17, 'B · Arona / Las Chafiras (2017)', '#E2ECF7', '#3B516B')
draw_detail(fig2.add_subplot(gs2[1, 1]), b_25, 'B · 2025 + 64-D Expansion Outline', '#FF79A8', '#FF2E7A', exp_mask=b_exp)

fig2.text(0.5, 0.016, 'Magenta outline = 64-D Embedding Rural → Urban change (2017 → 2025) · Matched Sentinel-2 contrast stretch per site · ~4.3 × 4.2 km window',
          color='#7A93AD', fontsize=8.2, ha='center')

out2_proj = os.path.join(OUT_DIR, 'tenerife_urban_expansion_details_2017_2025.png')
out2_art = os.path.join(ART_DIR, 'tenerife_urban_expansion_details_2017_2025.png')
fig2.savefig(out2_proj, dpi=200, facecolor='#0B1018')
shutil.copyfile(out2_proj, out2_art)
plt.close(fig2)
print('Saved Details PNG ->', out2_proj)
