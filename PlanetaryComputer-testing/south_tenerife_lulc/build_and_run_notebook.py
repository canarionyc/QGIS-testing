# Build and execute the South Tenerife Land Use Change notebook
# Adapted from Microsoft PlanetaryComputerExamples:
#   - datasets/io-lulc/io-lulc-annual-v02-example.ipynb
#   - datasets/sentinel-2-l2a/sentinel-2-l2a-example.ipynb

import os
import nbformat as nbf
from nbclient import NotebookClient

OUT_DIR = r"c:\dev\QGIS-testing\output\south_tenerife_lulc"
os.makedirs(OUT_DIR, exist_ok=True)
NB_PATH = os.path.join(OUT_DIR, "south_tenerife_lulc_change.ipynb")

nb = nbf.v4.new_notebook()
cells = []

cells.append(nbf.v4.new_markdown_cell(
"""# South of Tenerife: Decennial Land Use Change (2015-2025)

Adapted from Microsoft Planetary Computer example notebooks:
- `PlanetaryComputerExamples-main/datasets/io-lulc/io-lulc-annual-v02-example.ipynb` (Esri 10 m Annual LULC, 2017-2023)
- `PlanetaryComputerExamples-main/datasets/sentinel-2-l2a/sentinel-2-l2a-example.ipynb` (Sentinel-2 L2A 10 m, exact 10-year pair: 2015-12-18 vs 2025-12-07)

**Study Area:** 9 municipalities of South Tenerife (Adeje, Arona, San Miguel de Abona, Granadilla de Abona, Vilaflor, Guia de Isora, Santiago del Teide, Arico, Fasnia; 871.2 km^2).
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
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap
import matplotlib.patheffects as pe

import pystac_client
import planetary_computer
import stackstac
import rasterio
from rasterio.features import geometry_mask

OUT_DIR = r"c:\\dev\\QGIS-testing\\output\\south_tenerife_lulc"
os.makedirs(OUT_DIR, exist_ok=True)

# Clean mobile-friendly matplotlib defaults
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.edgecolor": "#444444",
    "figure.facecolor": "white",
    "axes.facecolor": "#eaf2f8",
    "savefig.dpi": 200,
})
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Load official Canary Islands municipal boundaries (South Tenerife)
mun_path = r"c:\\dev\\QGIS-testing\\data\\gobcan_unidades-administrativas_municipios\\municipios.shp"
gdf = gpd.read_file(mun_path)

south_codes = [
    "38001",  # Adeje
    "38006",  # Arona
    "38035",  # San Miguel de Abona
    "38017",  # Granadilla de Abona
    "38052",  # Vilaflor
    "38019",  # Guia de Isora
    "38040",  # Santiago del Teide
    "38005",  # Arico
    "38012",  # Fasnia
]
south = gdf[gdf["codmun"].astype(str).isin(south_codes)].to_crs(epsg=32628).copy()
south_ll = south.to_crs(epsg=4326)
bbox = [float(x) for x in south_ll.total_bounds]

print("Municipalities:", len(south))
print("Total land area (km2):", round(south.geometry.area.sum() / 1e6, 2))
print("WGS84 bbox:", [round(x, 4) for x in bbox])
"""
))

cells.append(nbf.v4.new_markdown_cell(
"""## Part 1: Esri 10 m Annual Land Use / Land Cover (`io-lulc-annual-v02`, 2017-2023)

This is the longest continuous 10 m classified LULC series hosted on Microsoft Planetary Computer (7 annual maps: 2017 to 2023).
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Query Planetary Computer STAC API for io-lulc-annual-v02
catalog = pystac_client.Client.open(
    "https://planetarycomputer.microsoft.com/api/stac/v1",
    modifier=planetary_computer.sign_inplace,
)

search = catalog.search(collections=["io-lulc-annual-v02"], bbox=bbox)
items = search.item_collection()
print(f"Found {len(items)} annual LULC items")

# Note: explicit epsg=32628, resolution=10, and rescale=False are required on modern stackstac
stack = (
    stackstac.stack(
        items,
        epsg=32628,
        resolution=10,
        dtype=np.ubyte,
        rescale=False,
        fill_value=np.uint8(255),
        bounds_latlon=bbox,
        sortby_date=False,
    )
    .assign_coords(
        time=pd.to_datetime([it.properties["start_datetime"] for it in items])
        .tz_convert(None)
        .to_numpy()
    )
    .sortby("time")
)

lulc = stack.squeeze().compute()
years = [pd.Timestamp(t).year for t in lulc.time.values]
print("Array shape (time, y, x):", lulc.shape, "| Years:", years)

# Extract class metadata and official colormap
collection = catalog.get_collection("io-lulc-annual-v02")
file_vals = collection.extra_fields["item_assets"]["data"]["file:values"]
val_to_name = {v["values"][0]: v["summary"] for v in file_vals}

with rasterio.open(items[0].assets["data"].href) as src:
    cmap_def = src.colormap(1)
    colors = [np.array(cmap_def[i]) / 255.0 for i in range(max(val_to_name.keys()) + 1)]
# Make Water slightly softer ocean blue and Built area vivid crimson for legibility
colors[1] = np.array([0.82, 0.91, 0.96, 1.0])
colors[7] = np.array([0.84, 0.19, 0.15, 1.0])
colors[5] = np.array([0.95, 0.68, 0.18, 1.0])
colors[2] = np.array([0.18, 0.49, 0.20, 1.0])
colors[11] = np.array([0.87, 0.85, 0.72, 1.0])
colors[8] = np.array([0.62, 0.56, 0.50, 1.0])
lulc_cmap = ListedColormap(colors)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Compute land-masked annual areas and municipal Built Area change
dx = float(abs(lulc.x[1] - lulc.x[0]))
dy = float(abs(lulc.y[1] - lulc.y[0]))
px_km2 = (dx * dy) / 1e6
px_ha = (dx * dy) / 1e4
transform = rasterio.transform.from_origin(
    float(lulc.x[0]) - dx / 2.0, float(lulc.y[0]) + dy / 2.0, dx, dy
)

land_mask = ~geometry_mask(
    south.geometry,
    out_shape=(lulc.sizes["y"], lulc.sizes["x"]),
    transform=transform,
    invert=False,
)

# Annual totals (km2)
rows = []
for t in lulc.time.values:
    yr = pd.Timestamp(t).year
    vals = lulc.sel(time=t).values[land_mask]
    u, c = np.unique(vals, return_counts=True)
    row = {"year": yr}
    for ui, ci in zip(u, c):
        row[val_to_name.get(int(ui), str(ui))] = round(ci * px_km2, 3)
    rows.append(row)
area_df = pd.DataFrame(rows).set_index("year").fillna(0)
area_df.to_csv(os.path.join(OUT_DIR, "south_tenerife_lulc_yearly_km2.csv"))

# Per-municipality change 2017 -> 2023
a17 = lulc.sel(time="2017-01-01").values
a23 = lulc.sel(time="2023-01-01").values

short_names = {
    "38001": "Adeje",
    "38006": "Arona",
    "38035": "San Miguel",
    "38017": "Granadilla",
    "38052": "Vilaflor",
    "38019": "Guia de Isora",
    "38040": "Santiago Teide",
    "38005": "Arico",
    "38012": "Fasnia",
}

m_rows = []
for _, r in south.iterrows():
    code = str(r["codmun"])
    mm = ~geometry_mask(
        [r.geometry],
        out_shape=(lulc.sizes["y"], lulc.sizes["x"]),
        transform=transform,
        invert=False,
    )
    b17 = (a17[mm] == 7).sum() * px_ha
    b23 = (a23[mm] == 7).sum() * px_ha
    t17 = (a17[mm] == 2).sum() * px_ha
    t23 = (a23[mm] == 2).sum() * px_ha
    c17 = (a17[mm] == 5).sum() * px_ha
    c23 = (a23[mm] == 5).sum() * px_ha
    gross_new_b = ((a17[mm] != 7) & (a23[mm] == 7)).sum() * px_ha
    m_rows.append({
        "codmun": code,
        "municipality": short_names[code],
        "built_2017_ha": round(b17, 1),
        "built_2023_ha": round(b23, 1),
        "built_net_ha": round(b23 - b17, 1),
        "built_gross_gain_ha": round(gross_new_b, 1),
        "trees_net_ha": round(t23 - t17, 1),
        "crops_net_ha": round(c23 - c17, 1),
    })

mun_df = pd.DataFrame(m_rows).sort_values("built_net_ha", ascending=False)
mun_df.to_csv(os.path.join(OUT_DIR, "south_tenerife_municipality_change_ha.csv"), index=False)

# Gross sources of NEW Built Area (2017 -> 2023)
gained_built = land_mask & (a17 != 7) & (a23 == 7)
u_g, c_g = np.unique(a17[gained_built], return_counts=True)
src_rows = [
    {"from_class": val_to_name.get(int(ui), str(ui)), "ha": round(ci * px_ha, 1), "pct": round(ci / gained_built.sum() * 100.0, 1)}
    for ui, ci in sorted(zip(u_g, c_g), key=lambda x: -x[1])
]
src_df = pd.DataFrame(src_rows)
src_df.to_csv(os.path.join(OUT_DIR, "south_tenerife_new_built_sources.csv"), index=False)

print("=== Annual Area (km2) ===")
print(area_df[["Built area", "Crops", "Trees", "Bare ground", "Rangeland"]])
print("\\n=== Municipal Built Area Change (ha, 2017 -> 2023) ===")
print(mun_df[["municipality", "built_2017_ha", "built_2023_ha", "built_net_ha", "built_gross_gain_ha", "trees_net_ha"]])
print("\\n=== Gross New Built Area Sources (ha) ===")
print(src_df)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 1: Mobile-optimized 3-panel LULC & Change Map (2017 vs 2023)
extent = [
    float(lulc.x.min()), float(lulc.x.max()),
    float(lulc.y.min()), float(lulc.y.max()),
]

# Mask ocean outside South Tenerife to class 1 (soft ocean blue)
m17 = np.where(land_mask, a17, 1)
m23 = np.where(land_mask, a23, 1)

# Change map classes:
# 0 = Ocean, 1 = Unchanged non-built land, 2 = Persistent Built,
# 3 = New Built Gain (2017->2023), 4 = Tree Loss (2017->2023), 5 = New Crops
chg = np.zeros_like(a17, dtype=np.uint8)
chg[land_mask] = 1
chg[land_mask & (a17 == 7) & (a23 == 7)] = 2
chg[land_mask & (a17 != 5) & (a23 == 5)] = 5
chg[land_mask & (a17 == 2) & (a23 != 2)] = 4
chg[land_mask & (a17 != 7) & (a23 == 7)] = 3

chg_cmap = ListedColormap([
    "#d2e7f5",  # 0 Ocean
    "#eceae2",  # 1 Other land
    "#555b66",  # 2 Persistent built
    "#e6192e",  # 3 New Built Gain
    "#ff7f00",  # 4 Tree Loss
    "#2ca02c",  # 5 New Crops
])

# Key towns/labels in UTM 28N for spatial orientation
label_pts = [
    ("Adeje", 330500, 3112000),
    ("Arona", 335500, 3106000),
    ("San Miguel", 342500, 3107500),
    ("Granadilla", 348500, 3111000),
    ("Vilaflor", 339500, 3116000),
    ("Guia de Isora", 323500, 3121000),
    ("Arico", 356000, 3119500),
]

fig, axes = plt.subplots(3, 1, figsize=(7.5, 16.5), constrained_layout=True)

# Panel A: 2017
axes[0].imshow(m17, extent=extent, cmap=lulc_cmap, vmin=0, vmax=len(colors), interpolation="nearest")
south.boundary.plot(ax=axes[0], color="#222222", linewidth=0.8, alpha=0.85)
axes[0].set_title("A. South Tenerife Land Use - 2017 (Esri 10 m)", pad=8)

# Panel B: 2023
axes[1].imshow(m23, extent=extent, cmap=lulc_cmap, vmin=0, vmax=len(colors), interpolation="nearest")
south.boundary.plot(ax=axes[1], color="#222222", linewidth=0.8, alpha=0.85)
axes[1].set_title("B. South Tenerife Land Use - 2023 (Esri 10 m)", pad=8)

# Shared LULC legend under Panel B
lulc_handles = [
    mpatches.Patch(color=colors[7], label="Built area"),
    mpatches.Patch(color=colors[5], label="Crops"),
    mpatches.Patch(color=colors[2], label="Trees"),
    mpatches.Patch(color=colors[11], label="Rangeland"),
    mpatches.Patch(color=colors[8], label="Bare ground"),
]
axes[1].legend(
    handles=lulc_handles, loc="lower right", frameon=True,
    facecolor="white", framealpha=0.92, fontsize=9.5, ncol=2
)

# Panel C: 2017 -> 2023 Change Hotspots
axes[2].imshow(chg, extent=extent, cmap=chg_cmap, vmin=0, vmax=5, interpolation="nearest")
south.boundary.plot(ax=axes[2], color="#222222", linewidth=0.9, alpha=0.9)
axes[2].set_title("C. Key Transitions: 2017 -> 2023 (10 m)", pad=8)

chg_handles = [
    mpatches.Patch(color="#e6192e", label="New Built (+1,526 ha gross)"),
    mpatches.Patch(color="#555b66", label="Persistent Built"),
    mpatches.Patch(color="#ff7f00", label="Tree Loss (-1,385 ha net)"),
    mpatches.Patch(color="#2ca02c", label="New Crops"),
]
axes[2].legend(
    handles=chg_handles, loc="lower right", frameon=True,
    facecolor="white", framealpha=0.95, fontsize=9.5, ncol=1
)

for ax in axes:
    ax.set_xticks([])
    ax.set_yticks([])
    for name, lx, ly in label_pts:
        ax.text(
            lx, ly, name, fontsize=8.5, fontweight="bold", color="#111111",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.4, foreground="white")],
        )

fig.suptitle(
    "South of Tenerife Land Use Change (2017-2023)\\nMicrosoft Planetary Computer | io-lulc-annual-v02",
    fontsize=14, fontweight="bold"
)
p1 = os.path.join(OUT_DIR, "01_south_tenerife_lulc_2017_2023.png")
fig.savefig(p1, bbox_inches="tight")
plt.show()
print("Saved:", p1)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 2: Mobile-optimized Statistical Summary (Trajectories, Municipalities, Sources)
fig, axes = plt.subplots(3, 1, figsize=(7.5, 14.5), constrained_layout=True)

# Panel A: Annual trajectories (2017-2023)
ax = axes[0]
ax.set_facecolor("white")
yrs = area_df.index.values
ax.plot(yrs, area_df["Built area"], marker="o", lw=2.6, color="#d62728", label="Built area")
ax.plot(yrs, area_df["Crops"], marker="s", lw=2.2, color="#e69f00", label="Crops")
ax.plot(yrs, area_df["Trees"], marker="^", lw=2.2, color="#2e7d32", label="Trees")
ax.plot(yrs, area_df["Bare ground"], marker="d", lw=2.0, color="#8c7a6b", label="Bare ground")
ax.set_title("A. Annual Land Cover Area (2017-2023, South Tenerife)", pad=8)
ax.set_ylabel(r"Area ($\\mathrm{km}^2$)")
ax.set_ylim(0, 192)
ax.set_xticks(yrs)
ax.grid(True, linestyle="--", alpha=0.35)
ax.legend(loc="upper center", frameon=True, facecolor="white", ncol=4, fontsize=9.0)
ax.annotate(
    "2023 drop: Arico pine wildfire\\n+ arid-rock classifier shift",
    xy=(2023, area_df.loc[2023, "Trees"]),
    xytext=(2019.0, 52.0),
    fontsize=8.8,
    bbox=dict(boxstyle="round,pad=0.35", fc="#fff8e1", ec="#d4a017"),
    arrowprops=dict(arrowstyle="->", color="#444444", lw=1.2),
)

# Panel B: Municipal Built Area Net Change (ha)
ax = axes[1]
ax.set_facecolor("white")
mdf_plot = mun_df.sort_values("built_net_ha", ascending=True)
bar_colors = ["#c62828" if v >= 0 else "#607d8b" for v in mdf_plot["built_net_ha"]]
bars = ax.barh(mdf_plot["municipality"], mdf_plot["built_net_ha"], color=bar_colors, height=0.68)
ax.axvline(0, color="#222222", lw=1.0)
ax.set_title("B. Net Built Area Change by Municipality (2017 -> 2023)", pad=8)
ax.set_xlabel("Net change (hectares)  |  Negative = arid/greenhouse reclassification")
ax.grid(True, axis="x", linestyle="--", alpha=0.35)
ax.set_xlim(mdf_plot["built_net_ha"].min() - 65, mdf_plot["built_net_ha"].max() + 65)
for bar, val in zip(bars, mdf_plot["built_net_ha"]):
    offset = 7 if val >= 0 else -7
    ha_align = "left" if val >= 0 else "right"
    ax.text(
        val + offset, bar.get_y() + bar.get_height() / 2.0,
        f"{val:+.0f} ha", va="center", ha=ha_align, fontsize=9.5, fontweight="bold", color="#222222"
    )

# Panel C: Where Gross New Built Area (1,526 ha) came from
ax = axes[2]
ax.set_facecolor("white")
top_src = src_df.head(4).iloc[::-1]
src_palette = {
    "Rangeland": "#c9c09b",
    "Crops": "#f2ae2e",
    "Bare ground": "#9e8e80",
    "Water": "#6baed6",
    "Trees": "#2e7d32",
}
scols = [src_palette.get(k, "#999999") for k in top_src["from_class"]]
bars2 = ax.barh(top_src["from_class"], top_src["ha"], color=scols, height=0.6, edgecolor="#444444", lw=0.6)
ax.set_title("C. Origin of Gross New Built Area (2017 -> 2023, Total: 1,526 ha)", pad=8)
ax.set_xlabel("Converted area (hectares)")
ax.grid(True, axis="x", linestyle="--", alpha=0.35)
ax.set_xlim(0, top_src["ha"].max() * 1.28)
for bar, (_, r) in zip(bars2, top_src.iterrows()):
    ax.text(
        r["ha"] + 15, bar.get_y() + bar.get_height() / 2.0,
        f"{r['ha']:.0f} ha ({r['pct']:.1f}%)", va="center", ha="left",
        fontsize=9.5, fontweight="bold", color="#222222"
    )

p2 = os.path.join(OUT_DIR, "02_south_tenerife_lulc_stats.png")
fig.savefig(p2, bbox_inches="tight")
plt.show()
print("Saved:", p2)
"""
))

cells.append(nbf.v4.new_markdown_cell(
"""## Part 2: Exact 10-Year Sentinel-2 L2A Comparison (Dec 2015 vs Dec 2025)

Because global neural-network LULC classifiers (`io-lulc-annual-v02`) stop in 2023 and can oscillate on volcanic rock and white agricultural greenhouses (*invernaderos*), we verify the true **10.0-year decennial change** directly with cloud-free Sentinel-2 L2A imagery from Planetary Computer:
- **Baseline:** `2015-12-18` (0.0-0.4% cloud)
- **Current:** `2025-12-07` (0.0% cloud)
- **Focus:** Primary coastal urban-growth corridor (Costa Adeje, Arona, San Miguel / Las Chafiras, Granadilla / El Medano / Port of Granadilla).
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Fetch matched 10-year cloud-free Sentinel-2 L2A pair (2015-12-18 vs 2025-12-07)
corridor_bbox = [-16.77, 27.998, -16.47, 28.135]

def load_s2_date(date_str):
    items_d = list(catalog.search(
        collections=["sentinel-2-l2a"],
        bbox=corridor_bbox,
        datetime=f"{date_str}/{date_str}",
    ).items())
    print(f"{date_str}: {len(items_d)} tiles -> {[it.properties.get('s2:mgrs_tile') for it in items_d]}")
    st = stackstac.stack(
        items_d,
        assets=["B04", "B03", "B02", "B08", "B11"],
        epsg=32628,
        resolution=20,
        bounds_latlon=corridor_bbox,
        dtype="float64",
        rescale=False,
        fill_value=np.nan,
    )
    # Mosaic overlapping tiles (28RCS + 28RCR) by median
    arr_d = st.median(dim="time", skipna=True).compute()
    # Account for Sentinel-2 Processing Baseline >= 04.00 (+1000 DN BOA offset since Jan 2022)
    yr = int(date_str[:4])
    offset = 1000.0 if yr >= 2022 else 0.0
    refl = np.clip((arr_d - offset) / 10000.0, 0.0, 1.0)
    return refl

s2_2015 = load_s2_date("2015-12-18")
s2_2025 = load_s2_date("2025-12-07")
print("S2 corridor shape (band, y, x):", s2_2015.shape)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 3: True 10-Year Sentinel-2 Comparison (Dec 2015 vs Dec 2025) + Construction/Impervious Change
def to_rgb(da):
    # B04 (R), B03 (G), B02 (B) with consistent physical stretch (0.01 to 0.30 reflectance)
    rgb = np.stack([
        da.sel(band="B04").values,
        da.sel(band="B03").values,
        da.sel(band="B02").values,
    ], axis=-1)
    rgb = np.clip((rgb - 0.01) / 0.29, 0.0, 1.0)
    rgb = np.nan_to_num(rgb, nan=0.04)
    # Mild gamma for visual clarity on mobile OLED
    return np.power(rgb, 0.85)

rgb15 = to_rgb(s2_2015)
rgb25 = to_rgb(s2_2025)

# Compute NDBI (Built-up index) and NDVI (Vegetation index)
def indices(da):
    red = da.sel(band="B04").values
    nir = da.sel(band="B08").values
    swir = da.sel(band="B11").values
    ndvi = (nir - red) / (nir + red + 1e-6)
    ndbi = (swir - nir) / (swir + nir + 1e-6)
    bright = (da.sel(band="B04").values + da.sel(band="B03").values + da.sel(band="B02").values) / 3.0
    return ndvi, ndbi, bright

ndvi15, ndbi15, br15 = indices(s2_2015)
ndvi25, ndbi25, br25 = indices(s2_2025)

# Land mask for corridor
dx2 = float(abs(s2_2015.x[1] - s2_2015.x[0]))
dy2 = float(abs(s2_2015.y[1] - s2_2015.y[0]))
tr2 = rasterio.transform.from_origin(
    float(s2_2015.x[0]) - dx2 / 2.0, float(s2_2015.y[0]) + dy2 / 2.0, dx2, dy2
)
corridor_land = ~geometry_mask(
    south.geometry,
    out_shape=(s2_2015.sizes["y"], s2_2015.sizes["x"]),
    transform=tr2,
    invert=False,
)

# Highlight new impervious/construction/port works:
# Strong brightness increase OR coastal port reclamation (water -> land/concrete) OR built-up NDBI rise
d_bright = br25 - br15
d_ndvi = ndvi25 - ndvi15
d_ndbi = ndbi25 - ndbi15

# Mask ocean (except coastal reclamation like Port of Granadilla where br25 rose sharply)
ocean15 = (s2_2015.sel(band="B08").values < 0.04) & (~corridor_land)
reclaimed = ocean15 & (s2_2025.sel(band="B08").values > 0.08)

# Clean isolated bright sensor-noise speckles over open ocean in 2015/2025 RGB
open_sea = (~corridor_land) & (~reclaimed)
rgb15[open_sea & (rgb15.max(axis=-1) > 0.35)] = np.array([0.03, 0.05, 0.10])
rgb25[open_sea & (rgb25.max(axis=-1) > 0.35)] = np.array([0.03, 0.05, 0.10])

# Composite change score: surface brightening + vegetation loss / impervious gain
new_const = (corridor_land & (d_bright > 0.075) & (d_ndvi < 0.05)) | reclaimed
greening = corridor_land & (d_ndvi > 0.16) & (~new_const)

print(f"Corridor new bright/construction/port footprint (2015->2025): {new_const.sum() * dx2 * dy2 / 1e4:.1f} ha")
print(f"Corridor strong vegetation/greening gain (2015->2025): {greening.sum() * dx2 * dy2 / 1e4:.1f} ha")

ext2 = [
    float(s2_2015.x.min()), float(s2_2015.x.max()),
    float(s2_2015.y.min()), float(s2_2015.y.max()),
]

# Desaturated 2025 grayscale backdrop for change panel
gray25 = np.mean(rgb25, axis=-1)
chg_rgb = np.stack([gray25, gray25, gray25], axis=-1) * 0.78 + 0.12
chg_rgb[greening] = np.array([0.16, 0.72, 0.30])
chg_rgb[new_const] = np.array([0.92, 0.12, 0.22])

hotspots = [
    ("Costa Adeje", 329500, 3109000),
    ("Los Cristianos", 331800, 3103200),
    ("Las Chafiras", 341200, 3104800),
    ("TFS Airport", 345200, 3103000),
    ("El Medano", 349500, 3103000),
    ("Port Granadilla", 353000, 3107200),
]

fig, axes = plt.subplots(3, 1, figsize=(7.5, 13.8), constrained_layout=True)

axes[0].imshow(rgb15, extent=ext2)
south.boundary.plot(ax=axes[0], color="white", linewidth=0.7, alpha=0.75)
axes[0].set_title("A. Sentinel-2 True Color - 18 Dec 2015 (0.4% cloud)", pad=6)

axes[1].imshow(rgb25, extent=ext2)
south.boundary.plot(ax=axes[1], color="white", linewidth=0.7, alpha=0.75)
axes[1].set_title("B. Sentinel-2 True Color - 07 Dec 2025 (0.0% cloud)", pad=6)

axes[2].imshow(chg_rgb, extent=ext2)
south.boundary.plot(ax=axes[2], color="#111111", linewidth=0.7, alpha=0.75)
axes[2].set_title("C. 10-Year Spectral Change Hotspots (2015 -> 2025)", pad=6)
c_handles = [
    mpatches.Patch(color="#eb1f38", label="New urban / construction / port / greenhouses"),
    mpatches.Patch(color="#29b84d", label="Vegetation / greening gain"),
]
axes[2].legend(
    handles=c_handles, loc="lower left", frameon=True,
    facecolor="white", framealpha=0.92, fontsize=9.2
)

for ax in axes:
    ax.set_xlim(ext2[0], ext2[1])
    ax.set_ylim(ext2[2], ext2[3])
    ax.set_xticks([])
    ax.set_yticks([])
    for name, lx, ly in hotspots:
        ax.text(
            lx, ly, name, fontsize=8.3, fontweight="bold", color="#111111",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.4, foreground="white")],
        )

fig.suptitle(
    "South Tenerife Coastal Corridor: Exact 10-Year Change (2015-2025)\\nMicrosoft Planetary Computer | sentinel-2-l2a",
    fontsize=13.5, fontweight="bold"
)
p3 = os.path.join(OUT_DIR, "03_south_tenerife_decennial_s2_2015_2025.png")
fig.savefig(p3, bbox_inches="tight")
plt.show()
print("Saved:", p3)
"""
))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    },
    "language_info": {
        "name": "python",
        "version": "3.12",
    },
}

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Wrote notebook:", NB_PATH)

print("Executing notebook via nbclient...")
client = NotebookClient(nb, timeout=300, kernel_name="python3")
client.execute()

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Executed and saved notebook with outputs:", NB_PATH)
