# Build and execute the South Tenerife Sentinel-1 RTC C-band SAR notebook
# Adapted from Microsoft PlanetaryComputerExamples (read-only):
#   - datasets/sentinel-1-rtc/sentinel-1-rtc-example.ipynb
#   - datasets/sentinel-1-grd/sentinel-1-grd-example.ipynb

import os
import nbformat as nbf
from nbclient import NotebookClient

OUT_DIR = r"c:\dev\QGIS-testing\PlanetaryComputer-testing\sentinel1_sar_tenerife"
os.makedirs(OUT_DIR, exist_ok=True)
NB_PATH = os.path.join(OUT_DIR, "south_tenerife_sentinel1_rtc.ipynb")

nb = nbf.v4.new_notebook()
cells = []

cells.append(nbf.v4.new_markdown_cell(
"""# South of Tenerife: Sentinel-1 C-Band SAR (RTC) 2015-2025

Adapted from Microsoft Planetary Computer's `sentinel-1-rtc-example.ipynb` (kept read-only in `PlanetaryComputerExamples-main`).

**Dataset:** `sentinel-1-rtc` (Radiometrically Terrain Corrected C-band SAR, IW mode, dual-pol `VV` + `VH`, already terrain-flattened for Tenerife's steep volcanic topography).
- **Available STAC range (South Tenerife):** `2014-10-04` to `2026-12-21` (>12 years, Sentinel-1A/1B/1C/1D).
- **Goal:** Inspect 10-year radar backscatter change (`2015` vs `2025`) using matched orbit geometry (**Descending Orbit 96** and **Ascending Orbit 162**), and test how C-band SAR responds to **cemented urban construction vs. Canary Islands *invernaderos* (metal-frame plastic greenhouses)**.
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
import matplotlib.patheffects as pe

import pystac_client
import planetary_computer
import stackstac
import rasterio
from rasterio.features import geometry_mask

OUT_DIR = r"c:\\dev\\QGIS-testing\\PlanetaryComputer-testing\\sentinel1_sar_tenerife"
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.edgecolor": "#444444",
    "figure.facecolor": "white",
    "savefig.dpi": 200,
})
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Check Planetary Computer Sentinel-1 RTC and GRD date range over South Tenerife
catalog = pystac_client.Client.open(
    "https://planetarycomputer.microsoft.com/api/stac/v1",
    modifier=planetary_computer.sign_inplace,
)

mun_path = r"c:\\dev\\QGIS-testing\\data\\gobcan_unidades-administrativas_municipios\\municipios.shp"
gdf = gpd.read_file(mun_path)
south_codes = ["38001", "38006", "38035", "38017", "38052", "38019", "38040", "38005", "38012"]
south = gdf[gdf["codmun"].astype(str).isin(south_codes)].to_crs(epsg=32628).copy()

# Core South Tenerife coastal corridor (Costa Adeje -> Arona -> San Miguel -> Granadilla / Port)
corridor_bbox = [-16.77, 27.998, -16.47, 28.135]

for cid in ["sentinel-1-rtc", "sentinel-1-grd"]:
    first = list(catalog.search(
        collections=[cid], bbox=corridor_bbox,
        sortby=[{"field": "properties.datetime", "direction": "asc"}],
        limit=1, max_items=1
    ).items())
    last = list(catalog.search(
        collections=[cid], bbox=corridor_bbox,
        sortby=[{"field": "properties.datetime", "direction": "desc"}],
        limit=1, max_items=1
    ).items())
    d0 = first[0].datetime.strftime("%Y-%m-%d") if first else "N/A"
    d1 = last[0].datetime.strftime("%Y-%m-%d") if last else "N/A"
    print(f"{cid:16s} | South Tenerife range: {d0} -> {d1}")
"""
))

cells.append(nbf.v4.new_markdown_cell(
"""## Part 1: Multi-Pass Matched-Orbit Composites (Summer 2015 vs Summer 2025)

To suppress radar speckle and preserve identical viewing geometry over Tenerife's volcanic slopes, we build multi-pass dry-season medians (May-Oct) separately for **Descending Orbit 96** and **Ascending Orbit 162**, then subtract each orbit's land-median calibration offset (`~0.8-1.0 dB` between Sentinel-1A 2015 and Sentinel-1A/C 2025).
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Fetch multi-pass median VV and VH composites (2015 vs 2025, Desc 96 + Asc 162)
def load_s1_rtc_composite(year, orbit, state, max_n=8, res=20):
    items = list(catalog.search(
        collections=["sentinel-1-rtc"],
        bbox=corridor_bbox,
        datetime=f"{year}-05-01/{year}-10-31",
        query={
            "sat:orbit_state": {"eq": state},
            "sat:relative_orbit": {"eq": orbit},
        },
    ).items())
    # Deduplicate by acquisition date and keep dual-pol VV+VH scenes
    seen = set()
    uniq = []
    for it in sorted(items, key=lambda x: x.datetime):
        d = it.datetime.strftime("%Y-%m-%d")
        if d not in seen and "vv" in it.assets and "vh" in it.assets:
            seen.add(d)
            uniq.append(it)
    step = max(1, len(uniq) // max_n)
    sel = uniq[::step][:max_n]
    print(f"  {year} | {state:10s} orb {orbit:3d}: {len(uniq):2d} available -> median of {len(sel)} scenes")
    st = stackstac.stack(
        sel,
        assets=["vv", "vh"],
        epsg=32628,
        resolution=res,
        bounds_latlon=corridor_bbox,
        dtype="float64",
        rescale=False,
        fill_value=np.nan,
    )
    pos = st.where(st > 0)
    db_stack = 10.0 * np.log10(pos)
    med = db_stack.median(dim="time", skipna=True).compute()
    std = db_stack.std(dim="time", skipna=True).compute()
    return med, std

desc15, desc15_std = load_s1_rtc_composite(2015, 96, "descending", max_n=8, res=20)
desc25, desc25_std = load_s1_rtc_composite(2025, 96, "descending", max_n=8, res=20)
asc15, asc15_std = load_s1_rtc_composite(2015, 162, "ascending", max_n=8, res=20)
asc25, asc25_std = load_s1_rtc_composite(2025, 162, "ascending", max_n=8, res=20)

# Build land mask on exact raster grid
dx = float(abs(desc15.x[1] - desc15.x[0]))
dy = float(abs(desc15.y[1] - desc15.y[0]))
transform = rasterio.transform.from_origin(
    float(desc15.x[0]) - dx / 2.0, float(desc15.y[0]) + dy / 2.0, dx, dy
)
land_mask = ~geometry_mask(
    south.geometry,
    out_shape=(desc15.sizes["y"], desc15.sizes["x"]),
    transform=transform,
    invert=False,
)

# Relative radiometric normalization (subtract land-median drift between 2015 and 2025)
def norm_delta(a15, a25, band):
    raw = a25.sel(band=band).values - a15.sel(band=band).values
    drift = float(np.nanmedian(raw[land_mask]))
    return raw - drift, drift

dvv_desc, dr_vvd = norm_delta(desc15, desc25, "vv")
dvh_desc, dr_vhd = norm_delta(desc15, desc25, "vh")
dvv_asc, dr_vva = norm_delta(asc15, asc25, "vv")
dvh_asc, dr_vha = norm_delta(asc15, asc25, "vh")

print(f"Calibration drift removed (dB) | Desc VV:{dr_vvd:+.2f} VH:{dr_vhd:+.2f} | Asc VV:{dr_vva:+.2f} VH:{dr_vha:+.2f}")

# Dual-orbit average change (cancels single-side volcanic slope shadow/foreshortening)
dvv_dual = np.nanmean(np.stack([dvv_desc, dvv_asc], axis=0), axis=0)
dvh_dual = np.nanmean(np.stack([dvh_desc, dvh_asc], axis=0), axis=0)
vv25_dual = np.nanmean(np.stack([desc25.sel(band="vv").values, asc25.sel(band="vv").values], axis=0), axis=0)
vh25_dual = np.nanmean(np.stack([desc25.sel(band="vh").values, asc25.sel(band="vh").values], axis=0), axis=0)
vv15_dual = np.nanmean(np.stack([desc15.sel(band="vv").values, asc15.sel(band="vv").values], axis=0), axis=0)
vh15_dual = np.nanmean(np.stack([desc15.sel(band="vh").values, asc15.sel(band="vh").values], axis=0), axis=0)
std25_vv = np.nanmean(np.stack([desc25_std.sel(band="vv").values, asc25_std.sel(band="vv").values], axis=0), axis=0)

# Include reclaimed coastal structures (e.g. Port of Granadilla breakwater) where 2025 VV jumped sharply over water
reclaimed_sar = (~land_mask) & (vv15_dual < -16.0) & (vv25_dual > -11.0)
active_mask = land_mask | reclaimed_sar

# Strong structural SAR backscatter increase (both VV and VH up >= +3.0 dB, or coastal breakwater)
new_struct = (land_mask & (dvv_dual >= 3.0) & (dvh_dual >= 2.5) & (vv25_dual > -9.0)) | reclaimed_sar
# Strong backscatter decrease (surface flattening/grading, concrete apron, or demolished/cleared structure)
flattened = land_mask & (dvv_dual <= -3.0) & (dvh_dual <= -2.5)

px_ha = (dx * dy) / 1e4
print(f"Strong vertical/structural backscatter gain (2015->2025): {new_struct.sum() * px_ha:.1f} ha")
print(f"Strong backscatter drop / surface flattening (2015->2025): {flattened.sum() * px_ha:.1f} ha")
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Diagnostic: Compare C-band SAR signatures of Urban Concrete vs. Metal-Frame Greenhouses
# Sample representative 400m x 400m zones (UTM 28N)
sample_zones = {
    "Los Cristianos (dense urban)": (332200, 3104000),
    "Costa Adeje (resort urban)": (329500, 3108000),
    "Las Chafiras (industrial)": (341200, 3104800),
    "Guargacho (greenhouses)": (338000, 3101500),
    "Buzanada/Valle SL (greenhouses)": (336400, 3102600),
    "Malpais Rasca (volcanic rock)": (334200, 3100200),
    "TFS Airport runway (flat asphalt)": (345200, 3103200),
}

xs = desc25.x.values
ys = desc25.y.values
diag_rows = []
for label, (cx, cy) in sample_zones.items():
    mx = (xs >= cx - 250) & (xs <= cx + 250)
    my = (ys >= cy - 250) & (ys <= cy + 250)
    sub_vv = vv25_dual[np.ix_(my, mx)]
    sub_vh = vh25_dual[np.ix_(my, mx)]
    sub_std = std25_vv[np.ix_(my, mx)]
    sub_dvv = dvv_dual[np.ix_(my, mx)]
    ratio = sub_vh - sub_vv  # VH/VV in dB (depolarization ratio)
    diag_rows.append({
        "zone": label,
        "VV_2025_dB": round(float(np.nanmedian(sub_vv)), 2),
        "VH_2025_dB": round(float(np.nanmedian(sub_vh)), 2),
        "VH_minus_VV_dB": round(float(np.nanmedian(ratio)), 2),
        "VV_temp_std_dB": round(float(np.nanmedian(sub_std)), 2),
        "dVV_10yr_dB": round(float(np.nanmedian(sub_dvv)), 2),
    })

diag_df = pd.DataFrame(diag_rows)
diag_df.to_csv(os.path.join(OUT_DIR, "sar_zone_signatures_2015_2025.csv"), index=False)
print(diag_df.to_string(index=False))
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 1: Mobile-optimized 3-panel Sentinel-1 RTC Map (2015 RGB, 2025 RGB, 10-Yr Radar Change)
def sar_rgb(vv, vh):
    # R = VV (-16 to -1 dB), G = VH (-23 to -8 dB), B = VV - VH (3 to 12 dB)
    r = np.clip((vv + 16.0) / 15.0, 0.0, 1.0)
    g = np.clip((vh + 23.0) / 15.0, 0.0, 1.0)
    b = np.clip(((vv - vh) - 3.0) / 9.0, 0.0, 1.0)
    rgb = np.stack([r, g, b], axis=-1)
    return np.nan_to_num(rgb, nan=0.05)

rgb15 = sar_rgb(vv15_dual, vh15_dual)
rgb25 = sar_rgb(vv25_dual, vh25_dual)

# Change backdrop: grayscale 2025 VV with red (new vertical structure) and cyan (flattening/grading)
gray25 = np.clip((vv25_dual + 18.0) / 16.0, 0.0, 1.0)
gray25 = np.nan_to_num(gray25, nan=0.05)
chg_img = np.stack([gray25, gray25, gray25], axis=-1) * 0.78 + 0.08
chg_img[flattened] = np.array([0.05, 0.72, 0.90])
chg_img[new_struct] = np.array([0.96, 0.14, 0.20])

ext = [float(xs.min()), float(xs.max()), float(ys.min()), float(ys.max())]

hotspots = [
    ("Costa Adeje", 329500, 3109000),
    ("Los Cristianos", 331800, 3103200),
    ("Guargacho\\n(greenhouses)", 338200, 3101200),
    ("Las Chafiras", 341200, 3105200),
    ("TFS Airport", 345200, 3103000),
    ("El Medano", 349500, 3103000),
    ("Port Granadilla", 353000, 3107200),
]

fig, axes = plt.subplots(3, 1, figsize=(7.5, 14.2), constrained_layout=True)

axes[0].imshow(rgb15, extent=ext)
south.boundary.plot(ax=axes[0], color="white", linewidth=0.75, alpha=0.8)
axes[0].set_title("A. Sentinel-1 RTC Dual-Orbit Composite - Summer 2015 (VV/VH)", pad=6)

axes[1].imshow(rgb25, extent=ext)
south.boundary.plot(ax=axes[1], color="white", linewidth=0.75, alpha=0.8)
axes[1].set_title("B. Sentinel-1 RTC Dual-Orbit Composite - Summer 2025 (VV/VH)", pad=6)

axes[2].imshow(chg_img, extent=ext)
south.boundary.plot(ax=axes[2], color="#ffffff", linewidth=0.75, alpha=0.85)
axes[2].set_title("C. 10-Year C-Band Radar Backscatter Change (2015 -> 2025)", pad=6)

handles = [
    mpatches.Patch(color="#f52433", label=f"Strong structure gain >= +3 dB ({new_struct.sum()*px_ha:.0f} ha)"),
    mpatches.Patch(color="#0db8e6", label=f"Grading / flattening <= -3 dB ({flattened.sum()*px_ha:.0f} ha)"),
]
axes[2].legend(handles=handles, loc="lower right", frameon=True, facecolor="white", framealpha=0.93, fontsize=8.8)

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
    "South Tenerife: Sentinel-1 C-Band SAR (RTC) 2015-2025\\nMicrosoft Planetary Computer | Desc 96 + Asc 162",
    fontsize=13.2, fontweight="bold"
)
p1 = os.path.join(OUT_DIR, "01_south_tenerife_s1_rtc_2015_2025.png")
fig.savefig(p1, bbox_inches="tight")
plt.show()
print("Saved:", p1)
"""
))

cells.append(nbf.v4.new_code_cell(
"""# %% Plot 2: Concrete vs. Canarian Metal-Frame Greenhouses Radar Signature Diagnostic
fig, axes = plt.subplots(2, 1, figsize=(7.5, 10.2), constrained_layout=True)

# Panel A: VV & VH median backscatter by land type
ax = axes[0]
y_pos = np.arange(len(diag_df))
h = 0.36
ax.barh(y_pos + h/2, diag_df["VV_2025_dB"], height=h, color="#d95f02", label="VV backscatter (dB)")
ax.barh(y_pos - h/2, diag_df["VH_2025_dB"], height=h, color="#1b9e77", label="VH backscatter (dB)")
ax.set_yticks(y_pos)
ax.set_yticklabels(diag_df["zone"], fontsize=9.5)
ax.invert_yaxis()
ax.set_xlabel("Median Radar Backscatter (dB, closer to 0 = stronger reflection)")
ax.set_title("A. 2025 C-Band Backscatter: Urban Concrete vs. Greenhouses", pad=8)
ax.grid(True, axis="x", linestyle="--", alpha=0.35)
ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.95, fontsize=9.0)
ax.set_xlim(-25, 0)

# Panel B: Feature scatter (VV vs VH-VV depolarization) with collision-free leader offsets
ax = axes[1]
cat_colors = {
    "urban": "#c62828",
    "industrial": "#ef6c00",
    "greenhouses": "#2e7d32",
    "volcanic": "#6d4c41",
    "asphalt": "#455a64",
}
label_offsets = {
    "Los Cristianos (dense urban)": (10, 26, "left"),
    "Costa Adeje (resort urban)": (12, 10, "left"),
    "Las Chafiras (industrial)": (-14, -26, "right"),
    "Guargacho (greenhouses)": (0, -30, "center"),
    "Buzanada/Valle SL (greenhouses)": (-18, 12, "right"),
    "Malpais Rasca (volcanic rock)": (12, 10, "left"),
    "TFS Airport runway (flat asphalt)": (12, -16, "left"),
}
for _, r in diag_df.iterrows():
    z = r["zone"]
    zl = z.lower()
    col = "#455a64"
    for k, v in cat_colors.items():
        if k in zl:
            col = v
            break
    ax.scatter(r["VV_2025_dB"], r["VH_minus_VV_dB"], s=145, color=col, edgecolor="black", linewidth=0.9, zorder=4)
    ox, oy, ha_lbl = label_offsets.get(z, (10, 10, "left"))
    ax.annotate(
        z.split(" (")[0],
        (r["VV_2025_dB"], r["VH_minus_VV_dB"]),
        xytext=(ox, oy),
        textcoords="offset points",
        ha=ha_lbl, va="center", fontsize=8.8, fontweight="bold", color="#111111",
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#cccccc", alpha=0.92),
        arrowprops=dict(arrowstyle="-", color="#666666", lw=0.9),
        zorder=5,
    )

# Legend for categories
cat_handles = [
    mpatches.Patch(color="#c62828", label="Urban concrete"),
    mpatches.Patch(color="#ef6c00", label="Industrial"),
    mpatches.Patch(color="#2e7d32", label="Greenhouses"),
    mpatches.Patch(color="#6d4c41", label="Volcanic rock"),
    mpatches.Patch(color="#455a64", label="Flat asphalt"),
]
ax.legend(handles=cat_handles, loc="lower left", frameon=True, facecolor="white", framealpha=0.95, fontsize=8.5, ncol=2)
ax.set_xlabel("VV Backscatter (dB)")
ax.set_ylabel("Cross-Pol Ratio: VH - VV (dB)")
ax.set_title("B. Radar Separation Test: Concrete vs. Metal-Frame Greenhouses", pad=8)
ax.grid(True, linestyle="--", alpha=0.35)
ax.set_xlim(-17.8, -1.2)
ax.set_ylim(-8.3, -4.7)

fig.suptitle(
    "Diagnostic: Why Canary Islands Invernaderos Scatter Strongly in C-Band SAR",
    fontsize=12.5, fontweight="bold"
)
p2 = os.path.join(OUT_DIR, "02_s1_concrete_vs_greenhouses_diagnostic.png")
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

print("Executing Sentinel-1 RTC notebook via nbclient...")
client = NotebookClient(nb, timeout=360, kernel_name="python3")
client.execute()

with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print("Executed and saved:", NB_PATH)
