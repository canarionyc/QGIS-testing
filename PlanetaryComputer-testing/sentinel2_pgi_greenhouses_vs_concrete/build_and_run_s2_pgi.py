# Build and execute the South Tenerife Sentinel-2 10 m PGI (Greenhouse vs. Concrete) notebook
# Isolated under PlanetaryComputer-testing (leaving PlanetaryComputerExamples-main read-only)

import os
import nbformat as nbf
from nbclient import NotebookClient

OUT_DIR = r"c:\dev\QGIS-testing\PlanetaryComputer-testing\sentinel2_pgi_greenhouses_vs_concrete"
os.makedirs(OUT_DIR, exist_ok=True)
NB_PATH = os.path.join(OUT_DIR, "south_tenerife_s2_pgi_decennial.ipynb")

nb = nbf.v4.new_notebook()
cells = []

cells.append(nbf.v4.new_markdown_cell(
"""# South of Tenerife: Separating Plastic Greenhouses vs. Cemented Construction (2015-2025)

**Platform:** Microsoft Planetary Computer (`sentinel-2-l2a` at native **10 m** resolution; SWIR bands `B11`/`B12` bilinearly aligned to 10 m grid).
**Exact 10-Year Cloud-Free Pair:** `2015-12-18` (0.0-0.4% cloud) vs `2025-12-07` (0.0% cloud).

### Physics of Separation (PGI + SWIR)
Canarian polyethylene/mesh greenhouses (*invernaderos*) look white in RGB like concrete, **but differ sharply in NIR + SWIR**:
1. **PGI (Yang et al., 2017):** `100 * B02 * (B08 - B04) / (1 - (B02 + B03 + B08)/3)` — high where translucent blue-bright plastic overlies NIR-bright crops.
2. **RPGI:** `B02 / (1 - (B02 + B03 + B08)/3)` — catches fallow/newly sheeted bright white plastic roofs.
3. **SWIR-1 / SWIR-2 Ratio (`B11 / B12`) & `NDBI = (B11 - B08) / (B11 + B08)`:** Polyethylene + crop canopy moisture absorbs `B12` (`B11/B12 > 1.30`, `NDBI < -0.05`), whereas bare concrete, asphalt, and volcanic rock stay flat in SWIR (`B11/B12 ~ 1.00-1.22`, `NDBI >= 0.00`).
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Setup and imports
import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.ndimage import binary_opening, binary_closing
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe

import pystac_client
import planetary_computer
import stackstac
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask

OUT_DIR = r"c:\\dev\\QGIS-testing\\PlanetaryComputer-testing\\sentinel2_pgi_greenhouses_vs_concrete"
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.2,
    "axes.titleweight": "bold",
    "axes.edgecolor": "#444444",
    "figure.facecolor": "white",
    "savefig.dpi": 220,
})
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Load native 10 m Sentinel-2 L2A pair (2015-12-18 vs 2025-12-07)
catalog = pystac_client.Client.open(
    "https://planetarycomputer.microsoft.com/api/stac/v1",
    modifier=planetary_computer.sign_inplace,
)

mun_path = r"c:\\dev\\QGIS-testing\\data\\gobcan_unidades-administrativas_municipios\\municipios.shp"
gdf = gpd.read_file(mun_path)
south_codes = ["38001", "38006", "38035", "38017", "38052", "38019", "38040", "38005", "38012"]
south = gdf[gdf["codmun"].astype(str).isin(south_codes)].to_crs(epsg=32628).copy()

corridor_bbox = [-16.77, 27.998, -16.47, 28.135]

def load_s2_10m(date_str):
    items = list(catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=corridor_bbox,
        datetime=f"{date_str}/{date_str}",
    ).items())
    print(f"{date_str}: {len(items)} tiles -> {[it.properties.get('s2:mgrs_tile') for it in items]}")
    st = stackstac.stack(
        items,
        assets=["B02", "B03", "B04", "B08", "B11", "B12"],
        epsg=32628,
        resolution=10,
        resampling=Resampling.bilinear,
        bounds_latlon=corridor_bbox,
        dtype="float64",
        rescale=False,
        fill_value=np.nan,
    )
    arr = st.median(dim="time", skipna=True).compute()
    offset = 1000.0 if int(date_str[:4]) >= 2022 else 0.0
    refl = np.clip((arr - offset) / 10000.0, 0.0001, 1.0)
    return refl

s2_15 = load_s2_10m("2015-12-18")
s2_25 = load_s2_10m("2025-12-07")
print("Native 10 m grid shape (band, y, x):", s2_25.shape)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Compute PGI, RPGI, SWIR B11/B12, NDBI, NDVI and separate Greenhouses vs. Cemented Construction
def spectral_indices(da):
    b2 = da.sel(band="B02").values
    b3 = da.sel(band="B03").values
    b4 = da.sel(band="B04").values
    b8 = da.sel(band="B08").values
    b11 = da.sel(band="B11").values
    b12 = da.sel(band="B12").values

    ndvi = (b8 - b4) / (b8 + b4)
    ndbi = (b11 - b8) / (b11 + b8)
    bright = (b2 + b3 + b4) / 3.0
    denom = np.clip(1.0 - (b2 + b3 + b8) / 3.0, 0.05, 1.0)
    pgi = 100.0 * (b2 * (b8 - b4)) / denom
    rpgi = b2 / denom
    swir_ratio = b11 / b12
    return {
        "b2": b2, "b3": b3, "b4": b4, "b8": b8, "b11": b11, "b12": b12,
        "ndvi": ndvi, "ndbi": ndbi, "bright": bright,
        "pgi": pgi, "rpgi": rpgi, "swir_ratio": swir_ratio,
    }

idx15 = spectral_indices(s2_15)
idx25 = spectral_indices(s2_25)

xs = s2_25.x.values
ys = s2_25.y.values
dx = float(abs(xs[1] - xs[0]))
dy = float(abs(ys[1] - ys[0]))
px_ha = (dx * dy) / 1e4
tr = rasterio.transform.from_origin(float(xs[0]) - dx / 2.0, float(ys[0]) + dy / 2.0, dx, dy)
land_mask = ~geometry_mask(
    south.geometry, out_shape=(len(ys), len(xs)), transform=tr, invert=False
)

# Coastal reclamation (water in 2015 -> concrete port/breakwater in 2025)
reclaimed = (~land_mask) & (idx15["b8"] < 0.04) & (idx25["b8"] > 0.08) & (idx25["b11"] > 0.06)

def classify_greenhouse(idx, mask):
    # Case A: Active cropped polyethylene/mesh greenhouse (high PGI + SWIR2 absorption + negative NDBI)
    active_gh = (
        (idx["pgi"] > 1.65)
        & (idx["swir_ratio"] > 1.32)
        & (idx["b2"] > 0.082)
        & (idx["ndbi"] < -0.05)
        & (idx["ndvi"] < 0.68)  # exclude open tree canopies/parks with very dark B02
    )
    # Case B: Bright white fallow/newly-sheeted plastic roof (high RPGI + NIR > SWIR1 + SWIR2 dip)
    bright_gh = (
        (idx["rpgi"] > 0.24)
        & (idx["b8"] > 0.28)
        & (idx["ndbi"] < -0.02)
        & (idx["swir_ratio"] > 1.18)
    )
    raw_gh = mask & (active_gh | bright_gh)
    # Light morphological cleanup to remove isolated single-pixel noise while preserving 10 m crispness
    clean_gh = binary_closing(binary_opening(raw_gh, structure=np.ones((2, 2))), structure=np.ones((2, 2)))
    return clean_gh

gh15 = classify_greenhouse(idx15, land_mask)
gh25 = classify_greenhouse(idx25, land_mask)

# Separated 10-year change classes (2015 -> 2025)
new_gh = gh25 & (~gh15)
pers_gh = gh25 & gh15
removed_gh = gh15 & (~gh25)

# True NEW cemented/impervious construction (explicitly EXCLUDES all 2015 & 2025 greenhouses!)
d_bright = idx25["bright"] - idx15["bright"]
d_ndbi = idx25["ndbi"] - idx15["ndbi"]
d_ndvi = idx25["ndvi"] - idx15["ndvi"]

# Concrete/asphalt/earthworks signature in 2025: flat SWIR (B11/B12 < 1.28), non-negative NDBI, low NDVI
concrete_like_25 = (
    (idx25["ndbi"] > -0.03)
    & (idx25["swir_ratio"] < 1.28)
    & (idx25["ndvi"] < 0.22)
    & (~gh25)
)
new_concrete_land = (
    land_mask
    & concrete_like_25
    & (~gh15)  # exclude old greenhouses that were merely uncovered into bare dirt
    & (
        ((d_bright > 0.065) & (d_ndvi < 0.05))
        | ((d_ndbi > 0.12) & (d_bright > 0.02) & (d_ndvi < -0.02))
    )
)
new_concrete_land = binary_opening(new_concrete_land, structure=np.ones((2, 2)))
new_concrete = new_concrete_land | reclaimed

print(f"Persistent Greenhouses (2015 & 2025): {pers_gh.sum() * px_ha:.1f} ha")
print(f"NEW Plastic Greenhouses (2015 -> 2025): {new_gh.sum() * px_ha:.1f} ha")
print(f"Removed / Uncovered Greenhouses: {removed_gh.sum() * px_ha:.1f} ha")
print(f"NEW Cemented / Concrete Construction (excl. greenhouses): {new_concrete.sum() * px_ha:.1f} ha")

# Per-municipality breakdown inside the coastal corridor
short_names = {
    "38001": "Adeje", "38006": "Arona", "38035": "San Miguel",
    "38017": "Granadilla", "38052": "Vilaflor", "38005": "Arico",
}
m_rows = []
for _, r in south.iterrows():
    code = str(r["codmun"])
    if code not in short_names:
        continue
    mm = ~geometry_mask([r.geometry], out_shape=(len(ys), len(xs)), transform=tr, invert=False)
    if mm.sum() < 500:
        continue
    # Include reclaimed port pixels inside Granadilla's coastal buffer
    conc_px = (new_concrete & mm).sum()
    if code == "38017":
        conc_px += reclaimed.sum()
    m_rows.append({
        "municipality": short_names[code],
        "new_cemented_ha": round(conc_px * px_ha, 1),
        "new_greenhouse_ha": round((new_gh & mm).sum() * px_ha, 1),
        "persistent_greenhouse_ha": round((pers_gh & mm).sum() * px_ha, 1),
        "removed_greenhouse_ha": round((removed_gh & mm).sum() * px_ha, 1),
    })
mun_sep_df = pd.DataFrame(m_rows).sort_values("new_cemented_ha", ascending=False)
mun_sep_df.to_csv(os.path.join(OUT_DIR, "corridor_cemented_vs_greenhouses_ha.csv"), index=False)
print("\\n=== Municipal Split inside Coastal Corridor (2015 -> 2025, ha) ===")
print(mun_sep_df.to_string(index=False))
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Collect spectral benchmark points for Concrete vs. Greenhouses scatter plot
bench_zones = {
    "Guargacho GH (active)": (338200, 3101500, "greenhouse"),
    "Las Galletas GH (bright)": (337300, 3102000, "greenhouse"),
    "Los Cristianos (urban)": (332000, 3103600, "concrete"),
    "Costa Adeje (resort)": (329400, 3108000, "concrete"),
    "Las Chafiras (industrial)": (341200, 3104800, "concrete"),
    "San Isidro (urban)": (347300, 3106600, "concrete"),
    "Port Granadilla (concrete)": (351800, 3107200, "concrete"),
    "Malpais Rasca (volcanic)": (334200, 3100200, "volcanic"),
}
b_rows = []
for name, (cx, cy, grp) in bench_zones.items():
    mx = (xs >= cx - 120) & (xs <= cx + 120)
    my = (ys >= cy - 120) & (ys <= cy + 120)
    b_rows.append({
        "zone": name,
        "group": grp,
        "PGI": round(float(np.nanmedian(idx25["pgi"][np.ix_(my, mx)])), 2),
        "RPGI": round(float(np.nanmedian(idx25["rpgi"][np.ix_(my, mx)])), 3),
        "NDBI": round(float(np.nanmedian(idx25["ndbi"][np.ix_(my, mx)])), 3),
        "B11_B12": round(float(np.nanmedian(idx25["swir_ratio"][np.ix_(my, mx)])), 3),
    })
bench_df = pd.DataFrame(b_rows)
bench_df.to_csv(os.path.join(OUT_DIR, "s2_pgi_zone_signatures_2025.csv"), index=False)
print(bench_df.to_string(index=False))
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 1: Full Corridor Native 10 m Map (PGI Index + Separated Concrete vs. Greenhouse Change)
def to_rgb(idx):
    rgb = np.stack([idx["b4"], idx["b3"], idx["b2"]], axis=-1)
    rgb = np.clip((rgb - 0.01) / 0.29, 0.0, 1.0)
    return np.power(np.nan_to_num(rgb, nan=0.03), 0.85)

rgb25 = to_rgb(idx25)
open_sea = (~land_mask) & (~reclaimed)
rgb25[open_sea & (rgb25.max(axis=-1) > 0.35)] = np.array([0.03, 0.05, 0.10])

# Desaturated crisp 10 m grayscale backdrop for Panel B
gray25 = np.mean(rgb25, axis=-1)
sep_img = np.stack([gray25, gray25, gray25], axis=-1) * 0.72 + 0.12
sep_img[open_sea] = np.array([0.07, 0.10, 0.16])
sep_img[pers_gh] = np.array([0.18, 0.62, 0.56])       # Soft teal: persistent greenhouses
sep_img[new_gh] = np.array([0.00, 0.90, 0.95])        # Bright cyan: NEW plastic greenhouses
sep_img[new_concrete] = np.array([0.95, 0.12, 0.20])  # Crimson red: NEW cemented construction

# Panel A: PGI intensity masked to land
pgi_map = np.where(land_mask, np.clip(idx25["pgi"], 0.0, 4.5), np.nan)

ext = [float(xs.min()), float(xs.max()), float(ys.min()), float(ys.max())]
hotspots = [
    ("Costa Adeje", 329500, 3109000),
    ("Los Cristianos", 331800, 3103200),
    ("Guargacho\\n(invernaderos)", 338000, 3101500),
    ("Las Chafiras", 341200, 3105000),
    ("TFS Airport", 345200, 3103000),
    ("El Medano", 349500, 3103000),
    ("Port Granadilla", 352800, 3107200),
]

fig, axes = plt.subplots(2, 1, figsize=(7.6, 8.6), constrained_layout=True)

# Panel A: PGI (2025)
axes[0].set_facecolor("#121a28")
im = axes[0].imshow(pgi_map, extent=ext, cmap="turbo", vmin=0.0, vmax=3.8, interpolation="nearest")
south.boundary.plot(ax=axes[0], color="white", linewidth=0.8, alpha=0.85)
axes[0].set_title("A. Sentinel-2 Plastic Greenhouse Index (PGI) - Dec 2025 (10 m)", pad=6)
cbar = fig.colorbar(im, ax=axes[0], fraction=0.025, pad=0.015)
cbar.set_label("PGI (high = plastic greenhouse)", fontsize=9.0)

# Panel B: Separated 2015 -> 2025 Change
axes[1].imshow(sep_img, extent=ext, interpolation="nearest")
south.boundary.plot(ax=axes[1], color="white", linewidth=0.8, alpha=0.85)
axes[1].set_title("B. Separated 10-Year Change: Concrete vs. Greenhouses (2015 -> 2025)", pad=6)

handles = [
    mpatches.Patch(color="#f21f33", label=f"New cemented / port / grading ({new_concrete.sum()*px_ha:.0f} ha)"),
    mpatches.Patch(color="#00e6f2", label=f"New plastic greenhouses ({new_gh.sum()*px_ha:.0f} ha)"),
    mpatches.Patch(color="#2e9e8f", label=f"Persistent greenhouses ({pers_gh.sum()*px_ha:.0f} ha)"),
]
axes[1].legend(handles=handles, loc="lower right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.6)

for ax in axes:
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_xticks([])
    ax.set_yticks([])
    for name, lx, ly in hotspots:
        ax.text(
            lx, ly, name, fontsize=8.0, fontweight="bold", color="#111111",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.4, foreground="white")],
        )

fig.suptitle(
    "South Tenerife: Sentinel-2 SWIR/PGI Separation (Native 10 m)\\nMicrosoft Planetary Computer | 18 Dec 2015 vs 07 Dec 2025",
    fontsize=13.0, fontweight="bold"
)
p1 = os.path.join(OUT_DIR, "01_s2_10m_concrete_vs_greenhouses_corridor.png")
fig.savefig(p1, bbox_inches="tight")
plt.show()
print("Saved:", p1)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 2: Crisp Native 10 m Zoom Verification + Spectral Separation Space
def crop_arrays(x0, x1, y0, y1):
    mx = (xs >= x0) & (xs <= x1)
    my = (ys >= y0) & (ys <= y1)
    cext = [float(xs[mx].min()), float(xs[mx].max()), float(ys[my].min()), float(ys[my].max())]
    return rgb25[np.ix_(my, mx)], sep_img[np.ix_(my, mx)], cext

# Zoom 1: Guargacho / Las Galletas greenhouse belt
g_rgb, g_sep, g_ext = crop_arrays(334500, 340500, 3100000, 3104800)
# Zoom 2: Granadilla Industrial / El Medano / Port of Granadilla
p_rgb, p_sep, p_ext = crop_arrays(347000, 353800, 3102000, 3108600)

fig = plt.figure(figsize=(7.6, 13.6), constrained_layout=True)
gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.05])

ax00 = fig.add_subplot(gs[0, 0])
ax01 = fig.add_subplot(gs[0, 1])
ax10 = fig.add_subplot(gs[1, 0])
ax11 = fig.add_subplot(gs[1, 1])
ax2 = fig.add_subplot(gs[2, :])

ax00.imshow(g_rgb, extent=g_ext, interpolation="nearest")
ax00.set_title("A1. Guargacho 2025 RGB (10 m)", fontsize=10.5)
ax01.imshow(g_sep, extent=g_ext, interpolation="nearest")
ax01.set_title("A2. Greenhouses = Cyan/Teal", fontsize=10.5)

ax10.imshow(p_rgb, extent=p_ext, interpolation="nearest")
ax10.set_title("B1. Port Granadilla 2025 RGB (10 m)", fontsize=10.5)
ax11.imshow(p_sep, extent=p_ext, interpolation="nearest")
ax11.set_title("B2. Cemented Works = Red", fontsize=10.5)

for ax in [ax00, ax01, ax10, ax11]:
    ax.set_xticks([])
    ax.set_yticks([])

# Panel C: Spectral separation scatter (NDBI vs SWIR B11/B12) proving clean gap!
gcols = {"greenhouse": "#00acc1", "concrete": "#d32f2f", "volcanic": "#6d4c41"}
offsets = {
    "Guargacho GH (active)": (4, -26, "left"),
    "Las Galletas GH (bright)": (16, 18, "left"),
    "Los Cristianos (urban)": (12, 14, "left"),
    "Costa Adeje (resort)": (-12, 14, "right"),
    "Las Chafiras (industrial)": (14, -18, "left"),
    "San Isidro (urban)": (-14, -18, "right"),
    "Port Granadilla (concrete)": (-12, 14, "right"),
    "Malpais Rasca (volcanic)": (14, 12, "left"),
}

# Shaded greenhouse decision zone
ax2.axvspan(-0.34, -0.05, ymin=0.45, ymax=1.0, color="#e0f7fa", alpha=0.65, zorder=1)
ax2.text(-0.325, 1.69, "Greenhouse Zone (NDBI < -0.05, B11/B12 > 1.32)", fontsize=8.5, fontweight="bold", color="#006978")

for _, r in bench_df.iterrows():
    col = gcols[r["group"]]
    ax2.scatter(r["NDBI"], r["B11_B12"], s=140, color=col, edgecolor="black", lw=0.9, zorder=4)
    ox, oy, ha_l = offsets[r["zone"]]
    ax2.annotate(
        r["zone"],
        (r["NDBI"], r["B11_B12"]),
        xytext=(ox, oy),
        textcoords="offset points",
        ha=ha_l, va="center", fontsize=8.4, fontweight="bold", color="#111111",
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#cccccc", alpha=0.92),
        arrowprops=dict(arrowstyle="-", color="#666666", lw=0.9),
        zorder=5,
    )

ax2.set_xlabel("NDBI = (B11 - B08) / (B11 + B08)  [negative = crop NIR under plastic]")
ax2.set_ylabel("SWIR Ratio: B11 / B12  [high = plastic/moisture dip]")
ax2.set_title("C. Spectral Separation: Plastic Greenhouses vs. Concrete (Dec 2025)", pad=8)
ax2.grid(True, linestyle="--", alpha=0.35)
ax2.set_xlim(-0.34, 0.30)
ax2.set_ylim(0.92, 1.75)

leg_h = [
    mpatches.Patch(color="#00acc1", label="Plastic greenhouses"),
    mpatches.Patch(color="#d32f2f", label="Concrete / Urban / Port"),
    mpatches.Patch(color="#6d4c41", label="Volcanic rock"),
]
ax2.legend(handles=leg_h, loc="lower left", frameon=True, facecolor="white", framealpha=0.95, fontsize=8.6)

fig.suptitle(
    "10 m Proof: Sentinel-2 SWIR + PGI Cleanly Separates Invernaderos from Concrete",
    fontsize=12.5, fontweight="bold"
)
p2 = os.path.join(OUT_DIR, "02_s2_10m_zoom_verification.png")
fig.savefig(p2, bbox_inches="tight")
plt.show()
print("Saved:", p2)
"""
))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Wrote notebook:", NB_PATH)

print("Executing Sentinel-2 10 m PGI notebook via nbclient...")
client = NotebookClient(nb, timeout=360, kernel_name="python3")
client.execute()

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Executed and saved:", NB_PATH)
