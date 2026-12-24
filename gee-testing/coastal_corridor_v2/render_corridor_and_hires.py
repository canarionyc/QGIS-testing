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

OUT_DIR = r'C:\dev\QGIS-testing\gee-testing\coastal_corridor_v2'
ART_DIR = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314'
CHIPS_DIR = os.path.join(OUT_DIR, '_before_2017')

with open(os.path.join(OUT_DIR, 'corridor_v2_scoreboard.json'), encoding='utf-8') as f:
    scoreboard = json.load(f)

with open(os.path.join(OUT_DIR, 'coastal_zones_32628.geojson'), encoding='utf-8') as f:
    zones_gj = json.load(f)

with open(os.path.join(CHIPS_DIR, 'patches_32628.geojson'), encoding='utf-8') as f:
    patches_gj = json.load(f)

def binary_dilation_np(mask):
    p = np.pad(mask, 1, mode='constant', constant_values=False)
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out

def stretch_s2(arr):
    f = arr.astype(float)
    lo = np.percentile(f, 2, axis=(0, 1))
    hi = np.percentile(f, 98.5, axis=(0, 1))
    return np.clip((f - lo) / np.maximum(hi - lo, 1.0), 0, 1)

def iter_rings(geom):
    gtype = geom['type']
    coords = geom['coordinates']
    if gtype == 'Polygon':
        for ring in coords:
            yield ring
    elif gtype == 'MultiPolygon':
        for poly in coords:
            for ring in poly:
                yield ring

def add_metric_scalebar(ax, x0, y0, x1, y1, bar_m=200):
    span_x = x1 - x0
    span_y = y1 - y0
    sx = x0 + span_x * 0.045
    sy = y0 + span_y * 0.065
    ax.plot([sx, sx + bar_m], [sy, sy], color='#000000', lw=4.5, solid_capstyle='butt', zorder=12)
    ax.plot([sx, sx + bar_m], [sy, sy], color='#FFFFFF', lw=2.3, solid_capstyle='butt', zorder=13)
    ax.text(sx + bar_m / 2.0, sy + span_y * 0.022, f'{bar_m} m', color='#FFFFFF', fontsize=8.8, fontweight='bold',
            ha='center', va='bottom',
            bbox=dict(boxstyle='round,pad=0.16', facecolor='#0B1018', edgecolor='none', alpha=0.72), zorder=14)

plt.rcParams['font.sans-serif'] = ['DejaVu Sans']

# ==============================================================================
# IMAGE 1: 12-MUNICIPALITY COASTAL CORRIDOR OVERVIEW + RANKING BAR CHART
# ==============================================================================
BG_E0, BG_N0, BG_E1, BG_N1 = 316000.0, 3096000.0, 374000.0, 3147000.0
bg_img = np.array(Image.open(os.path.join(CHIPS_DIR, 'corridor_s2_2025_bg.png')).convert('RGB')).astype(float) / 255.0
ras_arr = np.array(Image.open(os.path.join(CHIPS_DIR, 'corridor_v2_aligned.tif')))

in_corr = (ras_arr > 0)
urb17 = (ras_arr == 2)
exp_v2 = (ras_arr == 3)

comp = bg_img * 0.36
comp[in_corr] = bg_img[in_corr] * 0.70
comp[urb17] = comp[urb17] * 0.42 + np.array([0.33, 0.72, 0.98]) * 0.58

exp_d1 = binary_dilation_np(exp_v2)
exp_d2 = binary_dilation_np(exp_d1)
comp[exp_d2] = comp[exp_d2] * 0.25 + np.array([1.0, 0.55, 0.05]) * 0.75
comp[exp_d1] = np.array([1.0, 0.12, 0.48])

fig1 = plt.figure(figsize=(8.2, 11.2), dpi=180, facecolor='#0B1018')
gs1 = GridSpec(2, 1, figure=fig1, height_ratios=[1.55, 1.0], hspace=0.18,
               left=0.04, right=0.96, top=0.905, bottom=0.055)

fig1.text(0.5, 0.962, 'SOUTH & WEST TENERIFE COASTAL CORRIDOR · TRUE URBAN EXPANSION v2',
          color='#FFFFFF', fontsize=12.0, fontweight='bold', ha='center', va='center')
fig1.text(0.5, 0.930, '12 Municipalities (2.5 km band · 263 km²) | 64-D Embeddings + S1 SAR + S2 NDVI | 51.2 ha (158 patches)',
          color='#9BB3CC', fontsize=8.5, ha='center', va='center')

ax_map = fig1.add_subplot(gs1[0])
ax_map.imshow(comp, extent=[BG_E0, BG_E1, BG_N0, BG_N1], origin='upper')
ax_map.set_facecolor('#0B1420')
ax_map.set_xticks([]); ax_map.set_yticks([])
for sp in ax_map.spines.values():
    sp.set_edgecolor('#243447')

for zf in zones_gj['features']:
    mname = zf['properties']['municipio']
    is_top2 = mname in ('Adeje', 'Granadilla de Abona')
    ec = '#FFD54F' if is_top2 else '#7A96B0'
    lw = 1.6 if is_top2 else 0.75
    for ring in iter_rings(zf['geometry']):
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        ax_map.plot(xs, ys, color=ec, lw=lw, zorder=5 if is_top2 else 3)

callouts = [
    ('#1 Adeje\n22.48 ha (44)',     328564, 3111939, 322200, 3102000, True),
    ('#2 Granadilla\n9.54 ha (23)', 350500, 3106500, 358500, 3100000, True),
    ('#3 Arona\n4.33 ha',           335500, 3104000, 339000, 3098500, False),
    ('#4 Candelaria\n3.82 ha',      365000, 3137500, 368500, 3129500, False),
    ('#5 Guía de Isora\n3.54 ha',   321500, 3120500, 323800, 3134500, False),
]
for txt, px, py, tx, ty, hi in callouts:
    ax_map.annotate(
        txt, xy=(px, py), xytext=(tx, ty),
        color='#FFFFFF' if hi else '#DCE8F5', fontsize=8.4 if hi else 7.6, fontweight='bold',
        ha='center', va='center',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='#101B29',
                  edgecolor='#FFD54F' if hi else '#4A6580', alpha=0.92, lw=1.2 if hi else 0.9),
        arrowprops=dict(arrowstyle='-', color='#FFD54F' if hi else '#7890A8', lw=1.2, shrinkA=2, shrinkB=4),
        zorder=8
    )

leg_h = [
    patches.Patch(facecolor='#FF1E6E', edgecolor='#FF8C0D', label='True Urban Expansion v2 (2017–2025)'),
    patches.Patch(facecolor='#54B8FA', edgecolor='none', label='Existing Urban (2017)'),
    patches.Patch(facecolor='none', edgecolor='#FFD54F', lw=1.6, label='Top 2 Municipalities (12.5 cm Verified)'),
]
ax_map.legend(handles=leg_h, loc='upper left', frameon=True, facecolor='#0E1724',
              edgecolor='#2E435A', fontsize=8.0, labelcolor='#EBF2FA', borderpad=0.45)

ax_bar = fig1.add_subplot(gs1[1])
ax_bar.set_facecolor('#101824')
names = [r['municipio'] for r in scoreboard][::-1]
vals = [r['expansion_clean_ha'] for r in scoreboard][::-1]
cnts = [r['patch_count'] for r in scoreboard][::-1]
y_pos = np.arange(len(names))
bar_cols = ['#FF1E6E' if n in ('Adeje', 'Granadilla de Abona') else '#4A90C4' for n in names]

ax_bar.barh(y_pos, vals, color=bar_cols, height=0.68, edgecolor='#0B1018', linewidth=0.6)
for y, v, c, n in zip(y_pos, vals, cnts, names):
    ax_bar.text(v + 0.35, y, f'{v:.2f} ha  ({c} patches)', color='#FFFFFF' if n in ('Adeje', 'Granadilla de Abona') else '#B8CBE0',
                fontsize=8.2, fontweight='bold' if n in ('Adeje', 'Granadilla de Abona') else 'normal', va='center')

ax_bar.set_yticks(y_pos)
ax_bar.set_yticklabels(names, color='#F0F6FC', fontsize=8.8, fontweight='bold')
ax_bar.set_xlim(0, max(vals) * 1.38)
ax_bar.set_xlabel('New True Urban Expansion 2017–2025 (ha, patches ≥ 400 m², greenhouses/solar/parks excluded)',
                  color='#9BB3CC', fontsize=8.2)
ax_bar.tick_params(axis='x', colors='#9BB3CC', labelsize=8.0)
ax_bar.grid(axis='x', color='#1D2B3D', lw=0.7)
for sp in ax_bar.spines.values():
    sp.set_edgecolor('#243447')

pos = ax_bar.get_position()
ax_bar.set_position([0.23, pos.y0, 0.73, pos.height])

out1_p = os.path.join(OUT_DIR, 'coastal_corridor_v2_overview.png')
fig1.savefig(out1_p, dpi=180, facecolor='#0B1018')
shutil.copyfile(out1_p, os.path.join(ART_DIR, 'coastal_corridor_v2_overview.png'))
plt.close(fig1)
print('Saved Overview ->', out1_p)

# ==============================================================================
# IMAGES 2 & 3: 12.5 CM GRAFCAN HIGH-RES VERIFICATION PLATES FOR TOP 2 MUNIS
# ==============================================================================
def render_hires_plate(out_name, muni_title, subtitle, site_specs):
    fig = plt.figure(figsize=(10.0, 14.4), dpi=200, facecolor='#0B1018')
    gs = GridSpec(3, 2, figure=fig, left=0.025, right=0.975, top=0.915, bottom=0.032, wspace=0.04, hspace=0.14)

    fig.text(0.5, 0.968, muni_title, color='#FFFFFF', fontsize=14.6, fontweight='bold', ha='center', va='center')
    fig.text(0.5, 0.940, subtitle, color='#9BB3CC', fontsize=9.8, ha='center', va='center')

    for row_idx, (sid, site_label, cx, cy, half, bar_m) in enumerate(site_specs):
        x0, y0, x1, y1 = cx - half, cy - half, cx + half, cy + half

        # Left: 2017 Sentinel-2 before
        s2_arr = stretch_s2(np.array(Image.open(os.path.join(CHIPS_DIR, f'{sid}_s2_2017.png')).convert('RGB')))
        ax_l = fig.add_subplot(gs[row_idx, 0])
        ax_l.imshow(s2_arr, extent=[x0, x1, y0, y1], origin='upper')
        ax_l.set_title(f'{site_label}  |  2017 (Sentinel-2)', color='#DCE8F5', fontsize=9.8, fontweight='bold', pad=6)
        ax_l.set_xticks([]); ax_l.set_yticks([])
        for sp in ax_l.spines.values(): sp.set_edgecolor('#3B516B'); sp.set_linewidth(1.3)
        add_metric_scalebar(ax_l, x0, y0, x1, y1, bar_m=bar_m)

        # Right: 12.5 cm GRAFCAN orthophoto + outline-only vector polygons!
        ortho = np.array(Image.open(os.path.join(CHIPS_DIR, f'{sid}_grafcan.png')).convert('RGB')).astype(float) / 255.0
        ax_r = fig.add_subplot(gs[row_idx, 1])
        ax_r.imshow(ortho, extent=[x0, x1, y0, y1], origin='upper')

        for pf in patches_gj['features']:
            for ring in iter_rings(pf['geometry']):
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
                    continue
                ax_r.plot(xs, ys, color='#000000', lw=3.0, zorder=7)
                ax_r.plot(xs, ys, color='#FF2E7A', lw=1.6, zorder=8)

        ax_r.set_xlim(x0, x1); ax_r.set_ylim(y0, y1)
        ax_r.set_title(f'{site_label}  |  12.5 cm GRAFCAN + Outline', color='#FF79A8', fontsize=9.8, fontweight='bold', pad=6)
        ax_r.set_xticks([]); ax_r.set_yticks([])
        for sp in ax_r.spines.values(): sp.set_edgecolor('#FF2E7A'); sp.set_linewidth(1.5)
        add_metric_scalebar(ax_r, x0, y0, x1, y1, bar_m=bar_m)

    fig.text(0.5, 0.012, 'Left: Sentinel-2 RGB (2017)  |  Right: IDECanarias / GRAFCAN 12.5 cm/px Orthophoto + Outline-only v2 boundary (0% interior fill)',
             color='#7A93AD', fontsize=8.0, ha='center')

    out_p = os.path.join(OUT_DIR, out_name)
    fig.savefig(out_p, dpi=200, facecolor='#0B1018')
    shutil.copyfile(out_p, os.path.join(ART_DIR, out_name))
    plt.close(fig)
    print('Saved HiRes Plate ->', out_p)

adeje_sites = [
    ('adeje_p1',  'Site 1 · #1 (12.27 ha)',          328564.0, 3111939.0, 420, 200),
    ('adeje_p2',  'Site 2 · #2 (2.94 ha)',           330665.0, 3106394.0, 280, 150),
    ('adeje_p13', 'Site 3 · #13 & #16 (1.63 ha)',    324845.0, 3113405.0, 280, 150),
]
render_hires_plate(
    'top1_adeje_hires_verification.png',
    '#1 ADEJE · HIGH-RES URBAN EXPANSION VERIFICATION (22.48 ha)',
    'Top 3 detected patches (2017–2025) · 12.5 cm GRAFCAN orthophoto with outline-only overlay',
    adeje_sites
)

granadilla_sites = [
    ('granadilla_p3', 'Site 1 · #3 & #26 (2.48 ha)', 352380.0, 3106900.0, 300, 150),
    ('granadilla_p4', 'Site 2 · #4 (1.81 ha)',       346462.0, 3101750.0, 280, 150),
    ('granadilla_p7', 'Site 3 · #7 (1.44 ha)',       348725.0, 3105886.0, 280, 150),
]
render_hires_plate(
    'top2_granadilla_hires_verification.png',
    '#2 GRANADILLA DE ABONA · HIGH-RES VERIFICATION (9.54 ha)',
    'Top 3 detected patches (2017–2025) · 12.5 cm GRAFCAN orthophoto with outline-only overlay',
    granadilla_sites
)
