# JRC GHSL (P2023A) Urban Expansion Pipeline for Tenerife via Google Earth Engine
# Layers: GHS_BUILT_S, GHS_BUILT_C (10 m), GHS_BUILT_H, GHS_SMOD_V2-0, GHS_POP
# Output folder: c:\dev\QGIS-testing\gee-testing\jrc_ghsl_tenerife

import io
import os
import json
import zipfile
import warnings
warnings.filterwarnings("ignore")

import ee
import requests
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import rasterio.features
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap, BoundaryNorm
import matplotlib.patheffects as pe

OUT_DIR = r"c:\dev\QGIS-testing\gee-testing\jrc_ghsl_tenerife"
os.makedirs(OUT_DIR, exist_ok=True)

ee.Initialize(project="gee-test-518516")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.2,
    "axes.titleweight": "bold",
    "axes.edgecolor": "#444444",
    "figure.facecolor": "white",
    "savefig.dpi": 210,
})

# %% 1. Load official Tenerife & South Tenerife municipal boundaries
mun_path = r"c:\dev\QGIS-testing\data\gobcan_unidades-administrativas_municipios\municipios.shp"
gdf = gpd.read_file(mun_path)
tenerife_gdf = gdf[gdf["isla"].astype(str).str.upper().str.contains("TENERIFE")].to_crs(epsg=32628).copy()

south_map = {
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
south_gdf = tenerife_gdf[tenerife_gdf["codmun"].astype(str).isin(south_map.keys())].copy()
south_gdf["short_name"] = south_gdf["codmun"].astype(str).map(south_map)

def gdf_to_ee_geom(df_sub, tol=0.0005):
    u = df_sub.to_crs(4326).geometry.union_all().simplify(tol)
    return ee.Geometry(json.loads(gpd.GeoSeries([u]).to_json())["features"][0]["geometry"])

south_ee = gdf_to_ee_geom(south_gdf)

# Build EE FeatureCollection of the 9 South Tenerife municipalities for fast server-side reduceRegions
mun_feats = []
for _, r in south_gdf.to_crs(4326).iterrows():
    geom_s = r.geometry.simplify(0.0005)
    gjson = json.loads(gpd.GeoSeries([geom_s]).to_json())["features"][0]["geometry"]
    mun_feats.append(ee.Feature(ee.Geometry(gjson), {
        "codmun": str(r["codmun"]),
        "municipality": r["short_name"],
    }))
south_fc = ee.FeatureCollection(mun_feats)

# %% 2. Server-side GHSL 50-year trajectory (1975-2030) for South Tenerife
print("Computing 1975-2030 GHSL trajectory (GHS_BUILT_S + GHS_POP)...")
bs_col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S")
pop_col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP")
bc_img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_C").first()
bh_img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_H").first()
smod_col = ee.ImageCollection("JRC/GHSL/P2023A/GHS_SMOD_V2-0")

epochs = ["1975", "1980", "1985", "1990", "1995", "2000", "2005", "2010", "2015", "2020", "2025", "2030"]

# Stack all epochs into one multi-band image for a single fast reduceRegion call!
stack_bands = []
for yr in epochs:
    bs = bs_col.filter(ee.Filter.eq("system:index", yr)).first()
    pop = pop_col.filter(ee.Filter.eq("system:index", yr)).first()
    stack_bands.append(bs.select("built_surface").rename(f"tot_{yr}"))
    stack_bands.append(bs.select("built_surface_nres").rename(f"nres_{yr}"))
    stack_bands.append(pop.select("population_count").rename(f"pop_{yr}"))

multi_ts = ee.Image.cat(stack_bands)
ts_res = multi_ts.reduceRegion(
    reducer=ee.Reducer.sum(),
    geometry=south_ee,
    scale=100,
    maxPixels=1e8,
).getInfo()

ts_rows = []
for yr in epochs:
    tot_km2 = ts_res[f"tot_{yr}"] / 1e6
    nres_km2 = ts_res[f"nres_{yr}"] / 1e6
    res_km2 = tot_km2 - nres_km2
    pop_n = ts_res[f"pop_{yr}"]
    m2_per_cap = (tot_km2 * 1e6 / pop_n) if pop_n > 0 else np.nan
    ts_rows.append({
        "year": int(yr),
        "total_built_km2": round(tot_km2, 3),
        "res_built_km2": round(res_km2, 3),
        "nres_built_km2": round(nres_km2, 3),
        "population": round(pop_n, 0),
        "m2_built_per_capita": round(m2_per_cap, 1),
    })

ts_df = pd.DataFrame(ts_rows)
ts_df.to_csv(os.path.join(OUT_DIR, "ghsl_south_tenerife_1975_2030.csv"), index=False)
print("=== South Tenerife GHSL Trajectory (1975-2030) ===")
print(ts_df.to_string(index=False))

# Per-municipality 1975 vs 2015 vs 2025 breakdown
mun_img = ee.Image.cat([
    bs_col.filter(ee.Filter.eq("system:index", "1975")).first().select(["built_surface", "built_surface_nres"], ["tot_1975", "nres_1975"]),
    bs_col.filter(ee.Filter.eq("system:index", "2015")).first().select(["built_surface", "built_surface_nres"], ["tot_2015", "nres_2015"]),
    bs_col.filter(ee.Filter.eq("system:index", "2025")).first().select(["built_surface", "built_surface_nres"], ["tot_2025", "nres_2025"]),
    pop_col.filter(ee.Filter.eq("system:index", "1975")).first().select("population_count").rename("pop_1975"),
    pop_col.filter(ee.Filter.eq("system:index", "2015")).first().select("population_count").rename("pop_2015"),
    pop_col.filter(ee.Filter.eq("system:index", "2025")).first().select("population_count").rename("pop_2025"),
])
mun_fc_res = mun_img.reduceRegions(
    collection=south_fc,
    reducer=ee.Reducer.sum(),
    scale=100,
).getInfo()

m_rows = []
for feat in mun_fc_res["features"]:
    p = feat["properties"]
    res75 = (p["tot_1975"] - p["nres_1975"]) / 1e4
    res15 = (p["tot_2015"] - p["nres_2015"]) / 1e4
    res25 = (p["tot_2025"] - p["nres_2025"]) / 1e4
    nr75 = p["nres_1975"] / 1e4
    nr15 = p["nres_2015"] / 1e4
    nr25 = p["nres_2025"] / 1e4
    m_rows.append({
        "municipality": p["municipality"],
        "built_1975_ha": round(p["tot_1975"] / 1e4, 1),
        "built_2015_ha": round(p["tot_2015"] / 1e4, 1),
        "built_2025_ha": round(p["tot_2025"] / 1e4, 1),
        "res_gain_1975_2025_ha": round(res25 - res75, 1),
        "nres_gain_1975_2025_ha": round(nr25 - nr75, 1),
        "tot_gain_1975_2025_ha": round((p["tot_2025"] - p["tot_1975"]) / 1e4, 1),
        "tot_gain_2015_2025_ha": round((p["tot_2025"] - p["tot_2015"]) / 1e4, 1),
        "pop_1975": round(p["pop_1975"], 0),
        "pop_2015": round(p["pop_2015"], 0),
        "pop_2025": round(p["pop_2025"], 0),
        "pop_gain_1975_2025": round(p["pop_2025"] - p["pop_1975"], 0),
    })

mun_df = pd.DataFrame(m_rows).sort_values("tot_gain_1975_2025_ha", ascending=False)
mun_df.to_csv(os.path.join(OUT_DIR, "ghsl_south_municipalities_1975_2025.csv"), index=False)
print("\n=== Municipal GHSL Summary (1975 -> 2025, ha & pop) ===")
print(mun_df[["municipality", "built_1975_ha", "built_2025_ha", "res_gain_1975_2025_ha", "nres_gain_1975_2025_ha", "pop_gain_1975_2025"]].to_string(index=False))

# %% 3. Helper to download GeoTIFF directly from GEE into EPSG:32628
def download_ee_geotiff(img, bbox_wgs84, scale, out_tif, crs="EPSG:32628"):
    region = ee.Geometry.Rectangle(bbox_wgs84, proj="EPSG:4326", geodesic=False)
    url = img.getDownloadURL({
        "region": region,
        "scale": scale,
        "crs": crs,
        "format": "GEO_TIFF",
    })
    resp = requests.get(url, timeout=180)
    resp.raise_for_status()
    with open(out_tif, "wb") as f:
        f.write(resp.content)
    print(f"Downloaded GeoTIFF ({os.path.getsize(out_tif)/1e3:.0f} KB): {os.path.basename(out_tif)}")
    return out_tif

corridor_bbox = [-16.77, 27.998, -16.47, 28.135]
island_bbox = [-16.95, 27.98, -16.10, 28.60]

# Download 1) 10 m GHS_BUILT_C (corridor)
tif_bc = download_ee_geotiff(
    bc_img.select("built_characteristics").toUint8(),
    corridor_bbox, scale=10,
    out_tif=os.path.join(OUT_DIR, "south_tenerife_ghs_built_c_2018_10m.tif"),
)

# Download 2) 100 m GHS_BUILT_H (corridor)
tif_bh = download_ee_geotiff(
    bh_img.select("built_height").toFloat(),
    corridor_bbox, scale=100,
    out_tif=os.path.join(OUT_DIR, "south_tenerife_ghs_built_h_2018_100m.tif"),
)

# Download 3) 100 m GHS_BUILT_S + GHS_POP multi-band (corridor: 1975, 2000, 2015, 2025)
bs_pop_img = ee.Image.cat([
    bs_col.filter(ee.Filter.eq("system:index", "1975")).first().select(["built_surface", "built_surface_nres"], ["bs_1975", "nres_1975"]),
    bs_col.filter(ee.Filter.eq("system:index", "2015")).first().select(["built_surface", "built_surface_nres"], ["bs_2015", "nres_2015"]),
    bs_col.filter(ee.Filter.eq("system:index", "2025")).first().select(["built_surface", "built_surface_nres"], ["bs_2025", "nres_2025"]),
    pop_col.filter(ee.Filter.eq("system:index", "1975")).first().select("population_count").rename("pop_1975"),
    pop_col.filter(ee.Filter.eq("system:index", "2015")).first().select("population_count").rename("pop_2015"),
    pop_col.filter(ee.Filter.eq("system:index", "2025")).first().select("population_count").rename("pop_2025"),
]).toFloat()
tif_bspop = download_ee_geotiff(
    bs_pop_img, corridor_bbox, scale=100,
    out_tif=os.path.join(OUT_DIR, "south_tenerife_ghs_built_s_pop_1975_2025_100m.tif"),
)

# Download 4) 1 km GHS_SMOD_V2-0 (full Tenerife island: 1975, 2000, 2025)
smod_img = ee.Image.cat([
    smod_col.filter(ee.Filter.eq("system:index", "1975")).first().select("smod_code").rename("smod_1975"),
    smod_col.filter(ee.Filter.eq("system:index", "2000")).first().select("smod_code").rename("smod_2000"),
    smod_col.filter(ee.Filter.eq("system:index", "2025")).first().select("smod_code").rename("smod_2025"),
]).toUint8()
tif_smod = download_ee_geotiff(
    smod_img, island_bbox, scale=1000,
    out_tif=os.path.join(OUT_DIR, "tenerife_ghs_smod_1975_2025_1km.tif"),
)

# %% 4. Plot 1: 50-Year GHSL Dashboard for South Tenerife (1975-2025 + 2030 proj.)
fig, axes = plt.subplots(3, 1, figsize=(7.6, 13.8), constrained_layout=True)

# Panel A: Built Surface (Res vs Non-Res)
ax = axes[0]
obs = ts_df[ts_df["year"] <= 2020]
proj = ts_df[ts_df["year"] >= 2020]
ax.fill_between(obs["year"], 0, obs["res_built_km2"], color="#d32f2f", alpha=0.80, label="Residential built (observed)")
ax.fill_between(obs["year"], obs["res_built_km2"], obs["total_built_km2"], color="#1976d2", alpha=0.82, label="Non-residential built (observed)")
ax.fill_between(proj["year"], 0, proj["res_built_km2"], color="#d32f2f", alpha=0.35, hatch="//", edgecolor="#b71c1c")
ax.fill_between(proj["year"], proj["res_built_km2"], proj["total_built_km2"], color="#1976d2", alpha=0.35, hatch="//", edgecolor="#0d47a1")
ax.plot(ts_df["year"], ts_df["total_built_km2"], color="#111111", lw=2.0, marker="o", ms=4.5)
ax.axvline(2020, color="#333333", ls="--", lw=1.1)
ax.text(2020.6, 26.2, "JRC P2023A\nprojections\n(2025-2030)", fontsize=8.3, fontweight="bold", color="#333333", va="top")
ax.set_title("A. South Tenerife Building Footprint: Residential vs. Non-Residential", pad=6)
ax.set_ylabel(r"Built surface ($\mathrm{km}^2$)")
ax.set_ylim(0, 29.0)
ax.set_xlim(1974, 2031)
ax.grid(True, ls="--", alpha=0.35)
ax.legend(loc="lower left", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.8)

# Panel B: Population & Land Uptake per Capita
ax = axes[1]
ax2 = ax.twinx()
l1, = ax.plot(ts_df["year"], ts_df["population"] / 1e3, color="#2e7d32", lw=2.5, marker="s", ms=5, label="Population (thousands)")
l2, = ax2.plot(ts_df["year"], ts_df["m2_built_per_capita"], color="#ef6c00", lw=2.3, ls="--", marker="^", ms=5, label=r"Built $\mathrm{m}^2$ per capita")
ax.axvline(2020, color="#333333", ls="--", lw=1.0)
ax.set_title("B. Population Boom vs. Land Uptake per Capita (Densification)", pad=6)
ax.set_ylabel("Population (thousands)", color="#2e7d32", fontweight="bold")
ax2.set_ylabel(r"Built surface ($\mathrm{m}^2$ / person)", color="#ef6c00", fontweight="bold")
ax.set_ylim(100, 245)
ax2.set_ylim(95, 155)
ax.set_xlim(1974, 2031)
ax.grid(True, ls="--", alpha=0.35)
ax.legend(handles=[l1, l2], loc="lower center", frameon=True, facecolor="white", framealpha=0.95, fontsize=8.8, ncol=2)

# Panel C: Per-municipality 1975 -> 2025 Residential vs Non-Residential growth
ax = axes[2]
mdf = mun_df.sort_values("tot_gain_1975_2025_ha", ascending=True)
y_p = np.arange(len(mdf))
ax.barh(y_p, mdf["res_gain_1975_2025_ha"], color="#d32f2f", height=0.65, label="Residential gain (ha)")
ax.barh(y_p, mdf["nres_gain_1975_2025_ha"], left=mdf["res_gain_1975_2025_ha"], color="#1976d2", height=0.65, label="Non-residential gain (ha)")
ax.set_yticks(y_p)
ax.set_yticklabels(mdf["municipality"], fontsize=9.5)
ax.set_title("C. 50-Year Building Footprint Gain by Municipality (1975 -> 2025)", pad=6)
ax.set_xlabel("New built-up building surface (hectares)")
ax.set_xlim(0, mdf["tot_gain_1975_2025_ha"].max() * 1.32)
ax.grid(True, axis="x", ls="--", alpha=0.35)
ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.8)
for idx_i, (_, r) in enumerate(mdf.iterrows()):
    tot_h = r["tot_gain_1975_2025_ha"]
    pop_g = r["pop_gain_1975_2025"]
    ax.text(tot_h + 4, idx_i, f"+{tot_h:.0f} ha ({pop_g:+,.0f} pop)", va="center", ha="left", fontsize=8.5, fontweight="bold", color="#222222")

fig.suptitle(
    "South of Tenerife: JRC GHSL 50-Year Urbanization (1975-2025)\nGoogle Earth Engine | GHS_BUILT_S + GHS_POP (100 m)",
    fontsize=13.0, fontweight="bold"
)
p1 = os.path.join(OUT_DIR, "01_ghsl_50yr_trajectory_south_tenerife.png")
fig.savefig(p1, bbox_inches="tight")
plt.close(fig)
print("Saved:", p1)

# %% 5. Plot 2: Coastal Corridor 10 m GHS_BUILT_C + Building Height + Populated Growth
with rasterio.open(tif_bc) as src:
    bc_arr = src.read(1)
    bc_ext = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
with rasterio.open(tif_bh) as src:
    bh_arr = src.read(1)
    bh_ext = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
with rasterio.open(tif_bspop) as src:
    bs75, nr75, bs15, nr15, bs25, nr25, pop75, pop15, pop25 = [src.read(i) for i in range(1, 10)]
    bp_ext = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
    bp_tr = src.transform
    bp_shape = (src.height, src.width)

# Remap GHS_BUILT_C (10 m) into 6 clear visual classes:
# 0=Ocean/NoData, 1=Open land/roads/veg (1-5), 2=Res low (<=6m: 11,12),
# 3=Res mid/high (>6m: 13,14,15), 4=Non-Res low (<=6m: 21,22), 5=Non-Res mid/high (>6m: 23,24,25)
bc_vis = np.zeros_like(bc_arr, dtype=np.uint8)
bc_vis[(bc_arr >= 1) & (bc_arr <= 5)] = 1
bc_vis[np.isin(bc_arr, [11, 12])] = 2
bc_vis[np.isin(bc_arr, [13, 14, 15])] = 3
bc_vis[np.isin(bc_arr, [21, 22])] = 4
bc_vis[np.isin(bc_arr, [23, 24, 25])] = 5

# Mask ocean cleanly using South Tenerife municipal polygons on the 10 m grid
with rasterio.open(tif_bc) as src:
    land_10m = ~rasterio.features.geometry_mask(
        tenerife_gdf.geometry, out_shape=(src.height, src.width), transform=src.transform, invert=False
    )
bc_vis = np.where(land_10m, np.where(bc_vis == 0, 1, bc_vis), 0)

bc_cmap = ListedColormap([
    "#0f1724",  # 0 Ocean
    "#e8e6de",  # 1 Open space / land (incl. most greenhouses!)
    "#ff9800",  # 2 Residential low (<=6 m)
    "#d50000",  # 3 Residential mid/high (>6 m)
    "#42a5f5",  # 4 Non-Residential low (<=6 m)
    "#1a237e",  # 5 Non-Residential mid/high (>6 m)
])

land_100m = ~rasterio.features.geometry_mask(
    tenerife_gdf.geometry, out_shape=bp_shape, transform=bp_tr, invert=False
)
bh_plot = np.where(land_100m & (bh_arr > 0.5), bh_arr, np.nan)

# Panel C: Separate Populated Residential Growth vs Unpopulated Non-Res Growth (1975 -> 2025)
d_res = (bs25 - nr25) - (bs75 - nr75)
d_nres = nr25 - nr75
d_pop = pop25 - pop75
# Classes: 0=Ocean, 1=Unchanged land, 2=Pre-1975 urban core, 3=Populated Residential Expansion,
# 4=Unpopulated / Non-Res Expansion
exp_cls = np.zeros(bp_shape, dtype=np.uint8)
exp_cls[land_100m] = 1
exp_cls[land_100m & (bs75 >= 800)] = 2
exp_cls[land_100m & (d_nres >= 300) & (d_nres >= d_res)] = 4
exp_cls[land_100m & (d_res >= 300) & ((d_pop >= 2) | (pop25 >= 5))] = 3
exp_cmap = ListedColormap(["#0f1724", "#eceae2", "#616773", "#e53935", "#1e88e5"])

hotspots = [
    ("Costa Adeje", 329500, 3109000),
    ("Los Cristianos", 331800, 3103200),
    ("Guargacho\n(greenhouses)", 338000, 3101500),
    ("Las Chafiras", 341200, 3105000),
    ("TFS Airport", 345200, 3103000),
    ("El Medano", 349500, 3103000),
    ("Port Granadilla", 352800, 3107200),
]

fig, axes = plt.subplots(3, 1, figsize=(7.6, 13.8), constrained_layout=True)

# Panel A: GHS_BUILT_C 10 m
axes[0].imshow(bc_vis, extent=bc_ext, cmap=bc_cmap, vmin=0, vmax=5, interpolation="nearest")
south_gdf.boundary.plot(ax=axes[0], color="#333333", lw=0.75, alpha=0.85)
axes[0].set_title("A. GHS_BUILT_C (10 m, 2018): Residential vs. Non-Residential", pad=6)
h_bc = [
    mpatches.Patch(color="#d50000", label="Residential >6 m"),
    mpatches.Patch(color="#ff9800", label="Residential <=6 m"),
    mpatches.Patch(color="#1a237e", label="Non-Res >6 m"),
    mpatches.Patch(color="#42a5f5", label="Non-Res <=6 m"),
]
axes[0].legend(handles=h_bc, loc="lower right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.3, ncol=2)

# Panel B: GHS_BUILT_H 100 m
axes[1].set_facecolor("#0f1724")
axes[1].imshow(np.where(land_100m, 1.0, np.nan), extent=bh_ext, cmap=ListedColormap(["#e8e6de"]), interpolation="nearest")
im_h = axes[1].imshow(bh_plot, extent=bh_ext, cmap="inferno_r", vmin=2, vmax=18, interpolation="nearest")
south_gdf.boundary.plot(ax=axes[1], color="#333333", lw=0.75, alpha=0.85)
axes[1].set_title("B. GHS_BUILT_H (100 m, 2018): Average Building Height (m)", pad=6)
cb = fig.colorbar(im_h, ax=axes[1], fraction=0.025, pad=0.015)
cb.set_label("Height (m)", fontsize=8.8)

# Panel C: Populated Residential Expansion vs Non-Res Expansion (1975 -> 2025)
axes[2].imshow(exp_cls, extent=bp_ext, cmap=exp_cmap, vmin=0, vmax=4, interpolation="nearest")
south_gdf.boundary.plot(ax=axes[2], color="#333333", lw=0.75, alpha=0.85)
axes[2].set_title("C. GHS_BUILT_S + GHS_POP (1975 -> 2025): Populated Growth", pad=6)
h_ex = [
    mpatches.Patch(color="#e53935", label="Populated Residential Expansion"),
    mpatches.Patch(color="#1e88e5", label="Non-Residential / Industrial Expansion"),
    mpatches.Patch(color="#616773", label="Pre-1975 Urban Core"),
]
axes[2].legend(handles=h_ex, loc="lower right", frameon=True, facecolor="white", framealpha=0.94, fontsize=8.4)

for ax in axes:
    ax.set_xlim(bc_ext[0], bc_ext[1])
    ax.set_ylim(bc_ext[2], bc_ext[3])
    ax.set_xticks([])
    ax.set_yticks([])
    for name, lx, ly in hotspots:
        ax.text(
            lx, ly, name, fontsize=7.9, fontweight="bold", color="#111111",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.3, foreground="white")],
        )

fig.suptitle(
    "South Tenerife: JRC GHSL Morphology, Height & Populated Growth\nGoogle Earth Engine | GHS_BUILT_C (10 m) + BUILT_H + POP",
    fontsize=12.8, fontweight="bold"
)
p2 = os.path.join(OUT_DIR, "02_ghsl_10m_morphology_height_pop.png")
fig.savefig(p2, bbox_inches="tight")
plt.close(fig)
print("Saved:", p2)

# %% 6. Plot 3: Full Island DEGURBA (GHS_SMOD_V2-0) Evolution (1975 -> 2000 -> 2025)
with rasterio.open(tif_smod) as src:
    s75, s00, s25 = src.read(1), src.read(2), src.read(3)
    sm_ext = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
    sm_tr = src.transform
    sm_shape = (src.height, src.width)

island_1km = ~rasterio.features.geometry_mask(
    tenerife_gdf.geometry, out_shape=sm_shape, transform=sm_tr, invert=False
)

# Map SMOD codes (10,11,12,13,21,22,23,30) into clean ordinal 0..6
def remap_smod(arr):
    out = np.zeros_like(arr, dtype=np.uint8)
    out[island_1km & np.isin(arr, [10, 11, 12])] = 1  # Low-density rural
    out[island_1km & (arr == 13)] = 2                 # Rural cluster
    out[island_1km & (arr == 21)] = 3                 # Suburban / peri-urban
    out[island_1km & (arr == 22)] = 4                 # Semi-dense urban cluster
    out[island_1km & (arr == 23)] = 5                 # Dense urban cluster
    out[island_1km & (arr == 30)] = 6                 # Urban centre (city)
    return out

smod_cmap = ListedColormap([
    "#0f1724",  # 0 Ocean
    "#d9e6c3",  # 1 Rural (very low / low)
    "#a5c97a",  # 2 Rural cluster
    "#ffd54f",  # 3 Suburban / peri-urban
    "#ff8f00",  # 4 Semi-dense urban
    "#e53935",  # 5 Dense urban cluster
    "#7b1fa2",  # 6 Urban centre (city)
])

isl_labels = [
    ("Santa Cruz /\nLa Laguna", 370000, 3152000),
    ("Puerto de\nla Cruz", 347000, 3145000),
    ("Costa Adeje /\nArona", 332000, 3106000),
    ("Granadilla /\nSan Miguel", 347000, 3109000),
]

fig, axes = plt.subplots(3, 1, figsize=(7.5, 15.2), constrained_layout=True)
for ax, arr, title in zip(
    axes,
    [remap_smod(s75), remap_smod(s00), remap_smod(s25)],
    ["A. DEGURBA Settlement Grid - 1975", "B. DEGURBA Settlement Grid - 2000", "C. DEGURBA Settlement Grid - 2025"],
):
    ax.imshow(arr, extent=sm_ext, cmap=smod_cmap, vmin=0, vmax=6, interpolation="nearest")
    tenerife_gdf.boundary.plot(ax=ax, color="#333333", lw=0.45, alpha=0.65)
    south_gdf.dissolve().boundary.plot(ax=ax, color="white", lw=1.4, alpha=0.95)
    ax.set_title(title, pad=6)
    ax.set_xticks([])
    ax.set_yticks([])
    for name, lx, ly in isl_labels:
        ax.text(
            lx, ly, name, fontsize=8.3, fontweight="bold", color="#111111",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.3, foreground="white")],
        )

smod_handles = [
    mpatches.Patch(color="#7b1fa2", label="Urban Centre (30)"),
    mpatches.Patch(color="#e53935", label="Dense Urban Cluster (23)"),
    mpatches.Patch(color="#ff8f00", label="Semi-Dense Urban (22)"),
    mpatches.Patch(color="#ffd54f", label="Suburban / Peri-Urban (21)"),
    mpatches.Patch(color="#a5c97a", label="Rural Cluster (13)"),
    mpatches.Patch(color="#d9e6c3", label="Rural (11-12)"),
]
axes[2].legend(handles=smod_handles, loc="lower right", frameon=True, facecolor="white", framealpha=0.95, fontsize=8.3, ncol=2)

fig.suptitle(
    "Tenerife: Official EU DEGURBA Urbanization (1975 -> 2025)\nGoogle Earth Engine | JRC GHSL GHS_SMOD_V2-0 (1 km) | White = South Tenerife",
    fontsize=12.6, fontweight="bold"
)
p3 = os.path.join(OUT_DIR, "03_ghsl_smod_degurba_tenerife_1975_2025.png")
fig.savefig(p3, bbox_inches="tight")
plt.close(fig)
print("Saved:", p3)
print("ALL JRC GHSL OUTPUTS COMPLETE!")
