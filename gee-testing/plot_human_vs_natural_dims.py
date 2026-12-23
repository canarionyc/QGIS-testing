import json
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

with open(r'C:\dev\QGIS-testing\gee-testing\centroids.json') as f:
    raw = {int(k): np.array(v) for k, v in json.load(f).items()}

nat_ids = [10, 20, 30, 60]
nat_colors = {10: '#2ECC71', 20: '#82E0AA', 30: '#AED581', 60: '#B08D57'}
nat_labels = {10: 'Trees', 20: 'Shrub', 30: 'Grass', 60: 'Bare/Volcanic'}

human_dims = [1, 52, 59, 2, 32, 34, 15, 31, 29, 20]
natural_dims = [33, 8, 16, 55, 25, 17]

plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(6.8, 9.6), dpi=150, facecolor='#0B1018',
    gridspec_kw={'height_ratios': [1.65, 1.0], 'hspace': 0.34}
)

def draw_panel(ax, dims, title, subtitle):
    ax.set_facecolor('#101824')
    y_pos = np.arange(len(dims))[::-1]

    for y, d in zip(y_pos, dims):
        nvals = [raw[c][d] for c in nat_ids]
        nmin, nmax = min(nvals), max(nvals)
        # Shaded natural range bar
        ax.plot([nmin, nmax], [y, y], color='#4E6E62', lw=9, solid_capstyle='round', alpha=0.55, zorder=1)
        # Individual natural class dots
        for c in nat_ids:
            ax.scatter(raw[c][d], y, color=nat_colors[c], s=36, edgecolors='#0B1018', linewidths=0.6, zorder=3)
        # Cropland (human agriculture)
        ax.scatter(raw[40][d], y, color='#FFB300', marker='^', s=75, edgecolors='#0B1018', linewidths=0.8, zorder=4)
        # Built-up (direct urban human agency)
        ax.scatter(raw[50][d], y, color='#FF1E6E', marker='D', s=75, edgecolors='#FFFFFF', linewidths=0.8, zorder=5)

    ax.axvline(0, color='#334960', lw=0.9, ls='--', zorder=0)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([f'A{d:02d}' for d in dims], color='#F0F6FC', fontsize=10, fontweight='bold')
    ax.set_xlim(-0.42, 0.32)
    ax.tick_params(axis='x', colors='#9BB3CC', labelsize=8.5)
    ax.grid(axis='x', color='#1D2B3D', lw=0.7)
    for sp in ax.spines.values():
        sp.set_edgecolor('#243447')

    ax.set_title(title, color='#FFFFFF', fontsize=11.5, fontweight='bold', loc='left', pad=18)
    ax.text(0.0, 1.025, subtitle, transform=ax.transAxes, color='#8EA6BF', fontsize=8.4, va='bottom')

draw_panel(
    ax1, human_dims,
    'TOP HUMAN-AGENCY DIMENSIONS (Tenerife 64-D)',
    'Built-up (pink ◆) & Cropland (gold ▲) separate cleanly outside the natural range'
)
draw_panel(
    ax2, natural_dims,
    'TOP NATURAL-PROCESS DIMENSIONS (Biome / Geology)',
    'Wide spread from Forest (green) to Volcanic Rock (brown); Built-up sits inside'
)
ax2.set_xlabel('Mean Normalized 64-D Embedding Coordinate (Tenerife, 2021)', color='#9BB3CC', fontsize=9, labelpad=6)

# Unified compact legend at top of figure
handles = [
    plt.Line2D([0], [0], marker='D', color='none', markerfacecolor='#FF1E6E', markeredgecolor='#FFFFFF', markersize=7.5, label='Built-up (Urban)'),
    plt.Line2D([0], [0], marker='^', color='none', markerfacecolor='#FFB300', markeredgecolor='#0B1018', markersize=8, label='Cropland'),
    plt.Line2D([0], [0], color='#4E6E62', lw=7, alpha=0.65, label='Natural Range'),
    plt.Line2D([0], [0], marker='o', color='none', markerfacecolor='#2ECC71', markersize=6.5, label='Trees'),
    plt.Line2D([0], [0], marker='o', color='none', markerfacecolor='#82E0AA', markersize=6.5, label='Shrub'),
    plt.Line2D([0], [0], marker='o', color='none', markerfacecolor='#AED581', markersize=6.5, label='Grass'),
    plt.Line2D([0], [0], marker='o', color='none', markerfacecolor='#B08D57', markersize=6.5, label='Bare/Volcanic'),
]
fig.suptitle('ALPHAEARTH 64-D AXES · HUMAN AGENCY vs NATURAL PROCESSES', color='#FFFFFF', fontsize=12.5, fontweight='bold', y=0.975)
fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, 0.945), ncol=4,
           frameon=True, facecolor='#101824', edgecolor='#2A3F57', fontsize=8.0, labelcolor='#E6EFF8',
           columnspacing=1.0, handletextpad=0.4)

fig.subplots_adjust(left=0.11, right=0.96, top=0.835, bottom=0.065)

out_proj = r'C:\dev\QGIS-testing\gee-testing\tenerife_64d_human_vs_natural.png'
out_art = r'C:\Users\tglla\.gemini\antigravity\brain\ff793e82-7030-457a-baad-5b99b42c8314\tenerife_64d_human_vs_natural.png'
fig.savefig(out_proj, dpi=150, facecolor='#0B1018')
shutil.copyfile(out_proj, out_art)
plt.close(fig)
print('Saved ->', out_proj)
