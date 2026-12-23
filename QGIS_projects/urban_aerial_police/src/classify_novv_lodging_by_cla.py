"""Spatial Join of Canary Islands Extrahoteleros (non-VV) + Hoteleros to Land Class (CLA SRXX), ENP & CEE.

Combines:
  - coastal_corridor/enp_vv_audit/open_data/extrahoteleros_sin_vv_canarias.csv
  - coastal_corridor/enp_vv_audit/open_data/hoteleros_canarias.csv
  - coastal_corridor/enp_vv_audit/open_data/rcee_tenerife_index.csv

Performs exact EPSG:4083 point-in-polygon joins against:
  1. Full municipal SIPU CLA.shp (all 12 coastal corridor municipalities + Arona + SCT + Tacoronte + Puerto de la Cruz)
  2. National SIU CLASES_SUELO.shp fallback for remaining Tenerife municipalities without local SIPU CLA
  3. Protected Natural Areas (eennpp.shp, codigo LIKE 'T-%')
  4. Municipal Catastro parcels (12 coastal municipalities) -> official CEE lookup (rcee_tenerife_index.csv)

Outputs:
  - coastal_corridor/Canarias_Alojamientos_NoVV_Tenerife.gpkg
  - coastal_corridor/enp_vv_audit/Alojamientos_NoVV_LandClass_Report.md
  - PostGIS table: tenerife_coast.alojamientos_turisticos_novv

Run with System Python 3.12:
  C:\\Python312\\python.exe src\\classify_novv_lodging_by_cla.py --load-postgis
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from coastal_stage0_prepare import ENP_SHP, GIS_DATA_ROOT, MUNICIPALITIES  # noqa: E402
from enp_reverse_vacation_audit import (  # noqa: E402
    CORRIDOR_DIR,
    OGR2OGR,
    OUT_ROOT,
    find_municipal_paths,
    load_rcee_lookup,
)


OPEN_DIR = OUT_ROOT / "open_data"
EXTRA_CSV = OPEN_DIR / "extrahoteleros_sin_vv_canarias.csv"
HOT_CSV = OPEN_DIR / "hoteleros_canarias.csv"
OUT_GPKG = CORRIDOR_DIR / "Canarias_Alojamientos_NoVV_Tenerife.gpkg"
OUT_MD = OUT_ROOT / "Alojamientos_NoVV_LandClass_Report.md"
SIU_SHP = GIS_DATA_ROOT / "SIOSE" / "CLASES_SUELO_20250527" / "CLASES_SUELO.shp"

EXTRA_SIPU_CLAS = [
    ("38038", "Santa Cruz de Tenerife", GIS_DATA_ROOT / "Santa Cruz de Tenerife" / "140613-pgo-sct-sipu"),
    ("38043", "Tacoronte", GIS_DATA_ROOT / "Tacoronte"),
]


def normalize_sr_bucket(cla_zone: str) -> Tuple[str, bool]:
    """Normalize raw SIPU CLA etiqueta (e.g. SRPN-2, SRPA-1, SUC) into standardized SRXX / SU bucket."""
    z = (cla_zone or "").strip().upper()
    if not z:
        return "UNCLASSIFIED", False
    # Handle specific SR subtypes first
    for prefix in ("SRPN", "SRPA", "SRPT", "SRPP", "SRPI", "SRPC", "SRPH", "SRAS", "SRAR", "SRPE", "SRPO", "SRPM", "SRPG", "SRPCU"):
        if z.startswith(prefix):
            return prefix, True
    if z.startswith("SR") or "RUSTIC" in z or "RÚSTIC" in z or z.startswith("SNU"):
        return "SR_OTHER", True
    if z.startswith("SUS") or z.startswith("SUNP") or z.startswith("SUZ") or "URBANIZABLE" in z:
        return "SUNP_SUS", False
    if z.startswith("SU") or "URBANO" in z:
        return "SU", False
    return z[:16], False


def load_all_local_cla() -> gpd.GeoDataFrame:
    """Load all local Tenerife SIPU CLA shapefiles into one EPSG:4083 GeoDataFrame."""
    frames: List[gpd.GeoDataFrame] = []
    loaded_paths = set()

    for m in MUNICIPALITIES:
        _, cla_p = find_municipal_paths(m["codmun"], m["slug"])
        if cla_p and cla_p.exists() and str(cla_p) not in loaded_paths:
            loaded_paths.add(str(cla_p))
            try:
                g = gpd.read_file(cla_p)
                if g.crs is None:
                    g = g.set_crs("EPSG:32628").to_crs("EPSG:4083")
                elif g.crs.to_epsg() != 4083:
                    g = g.to_crs("EPSG:4083")
                et_col = next((c for c in ("ETIQUETA", "etiqueta", "CLASE", "clase", "TIPO") if c in g.columns), None)
                pl_col = next((c for c in ("TXTPLAN", "txtplan", "PLAN", "plan") if c in g.columns), None)
                if et_col:
                    sub = gpd.GeoDataFrame(
                        {
                            "cla_zone": g[et_col].fillna("").astype(str).str.strip(),
                            "cla_plan": g[pl_col].fillna("").astype(str).str.strip() if pl_col else "",
                            "cla_source": f"SIPU_{m['slug']}",
                            "geometry": g.geometry,
                        },
                        crs="EPSG:4083",
                    )
                    frames.append(sub)
            except Exception as exc:
                print(f"  [WARN] Failed reading CLA {cla_p}: {exc}")

    for codmun, mname, base_dir in EXTRA_SIPU_CLAS:
        if base_dir.exists():
            cands = sorted(base_dir.rglob("CLA.shp"))
            for cla_p in cands[:2]:
                if str(cla_p) in loaded_paths:
                    continue
                loaded_paths.add(str(cla_p))
                try:
                    g = gpd.read_file(cla_p)
                    if g.crs is None:
                        g = g.set_crs("EPSG:32628").to_crs("EPSG:4083")
                    elif g.crs.to_epsg() != 4083:
                        g = g.to_crs("EPSG:4083")
                    et_col = next((c for c in ("ETIQUETA", "etiqueta", "CLASE", "clase", "TIPO") if c in g.columns), None)
                    pl_col = next((c for c in ("TXTPLAN", "txtplan", "PLAN", "plan") if c in g.columns), None)
                    if et_col:
                        sub = gpd.GeoDataFrame(
                            {
                                "cla_zone": g[et_col].fillna("").astype(str).str.strip(),
                                "cla_plan": g[pl_col].fillna("").astype(str).str.strip() if pl_col else "",
                                "cla_source": f"SIPU_{codmun}",
                                "geometry": g.geometry,
                            },
                            crs="EPSG:4083",
                        )
                        frames.append(sub)
                except Exception as exc:
                    print(f"  [WARN] Failed reading extra CLA {cla_p}: {exc}")

    if not frames:
        return gpd.GeoDataFrame(columns=["cla_zone", "cla_plan", "cla_source", "geometry"], crs="EPSG:4083")
    merged = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs="EPSG:4083")
    print(f"Loaded local SIPU CLA polygons: {len(merged):,} (from {len(loaded_paths)} shapefiles)")
    return merged


def load_coastal_parcels() -> gpd.GeoDataFrame:
    """Load Catastro parcels across all 12 coastal municipalities for REFCAT -> CEE lookup."""
    frames: List[gpd.GeoDataFrame] = []
    for m in MUNICIPALITIES:
        cat_p, _ = find_municipal_paths(m["codmun"], m["slug"])
        if cat_p and cat_p.exists():
            try:
                p = gpd.read_file(cat_p, layer="cadastral_parcels", columns=["nationalCadastralReference"])
                if p.crs is None:
                    p = p.set_crs("EPSG:4083")
                elif p.crs.to_epsg() != 4083:
                    p = p.to_crs("EPSG:4083")
                p = p.rename(columns={"nationalCadastralReference": "parcel_refcat"})
                frames.append(p[["parcel_refcat", "geometry"]])
            except Exception as exc:
                print(f"  [WARN] Failed reading parcels {cat_p}: {exc}")
    if not frames:
        return gpd.GeoDataFrame(columns=["parcel_refcat", "geometry"], crs="EPSG:4083")
    merged = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs="EPSG:4083")
    print(f"Loaded coastal Catastro parcels: {len(merged):,}")
    return merged


def load_to_postgis(gpkg_path: Path, table_name: str = "tenerife_coast.alojamientos_turisticos_novv") -> None:
    pg_conn = "PG:host=localhost port=5432 dbname=urban_aerial_police user=postgres active_schema=tenerife_coast"
    cmd = [
        OGR2OGR,
        "-f", "PostgreSQL",
        pg_conn,
        str(gpkg_path),
        "alojamientos_novv_all",
        "-nln", table_name,
        "-overwrite",
        "-lco", "GEOMETRY_NAME=geom",
        "-lco", "SPATIAL_INDEX=GIST",
        "-t_srs", "EPSG:4083",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ogr2ogr PostGIS load failed: {res.stderr or res.stdout}")
    print(f"Loaded PostGIS table: {table_name}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Spatial join Extrahoteleros (non-VV) + Hoteleros to CLA SRXX, ENP & CEE.")
    parser.add_argument("--load-postgis", action="store_true", help="Load to PostGIS tenerife_coast.alojamientos_turisticos_novv")
    args = parser.parse_args()

    # 1. Load & combine Extrahoteleros (non-VV) + Hoteleros
    df_ex = pd.read_csv(EXTRA_CSV, sep=None, engine="python", dtype=str, on_bad_lines="skip")
    df_ex["dataset_source"] = "extrahoteleros_sin_vv"
    df_ho = pd.read_csv(HOT_CSV, sep=None, engine="python", dtype=str, on_bad_lines="skip")
    df_ho["dataset_source"] = "hoteleros"
    df_all = pd.concat([df_ex, df_ho], ignore_index=True)

    # Filter to Tenerife with valid coordinates
    tf = df_all[df_all["direccion_isla_nombre"].fillna("").str.lower().str.contains("tenerife")].copy()
    tf["lon"] = pd.to_numeric(tf["longitud"], errors="coerce")
    tf["lat"] = pd.to_numeric(tf["latitud"], errors="coerce")
    tf["plazas_num"] = pd.to_numeric(tf["plazas"], errors="coerce").fillna(0).astype(int)
    tf["unidades_num"] = pd.to_numeric(tf["unidades_explotacion"], errors="coerce").fillna(0).astype(int)

    valid_coords = tf["lon"].between(-17.2, -16.0) & tf["lat"].between(27.9, 28.7)
    n_bad = int((~valid_coords).sum())
    tf = tf[valid_coords].copy().reset_index(drop=True)
    print(f"Tenerife Extrahoteleros (non-VV) + Hoteleros: {len(tf):,} geocoded rows ({n_bad} missing/invalid coords skipped)")

    gdf = gpd.GeoDataFrame(
        {
            "est_id": tf["establecimiento_id"].fillna("").astype(str),
            "nombre": tf["establecimiento_nombre_comercial"].fillna("").astype(str),
            "dataset_source": tf["dataset_source"].astype(str),
            "modalidad": tf["establecimiento_modalidad"].fillna("").astype(str),
            "tipologia": tf["establecimiento_tipologia"].fillna("").astype(str),
            "clasificacion": tf["establecimiento_clasificacion"].fillna("").astype(str),
            "direccion": tf["direccion"].fillna("").astype(str),
            "municipio": tf["direccion_municipio_nombre"].fillna("").astype(str),
            "localidad": tf["direccion_localidad_nombre"].fillna("").astype(str),
            "cp": tf["direccion_codigo_postal"].fillna("").astype(str),
            "unidades": tf["unidades_num"],
            "plazas": tf["plazas_num"],
            "lat": tf["lat"].round(7),
            "lon": tf["lon"].round(7),
        },
        geometry=[Point(x, y) for x, y in zip(tf["lon"], tf["lat"])],
        crs="EPSG:4326",
    ).to_crs("EPSG:4083")
    gdf["row_idx"] = range(len(gdf))

    # 2. Spatial join to local SIPU CLA (exact point-in-polygon)
    cla_gdf = load_all_local_cla()
    j_cla = gpd.sjoin(gdf[["row_idx", "geometry"]], cla_gdf, how="left", predicate="within")
    j_cla = j_cla.drop_duplicates(subset=["row_idx"], keep="first").set_index("row_idx")
    gdf["cla_zone"] = gdf["row_idx"].map(j_cla["cla_zone"]).fillna("")
    gdf["cla_plan"] = gdf["row_idx"].map(j_cla["cla_plan"]).fillna("")
    gdf["cla_source"] = gdf["row_idx"].map(j_cla["cla_source"]).fillna("")

    # Fallback: national SIU CLASES_SUELO.shp for North/Central Tenerife points not covered by local SIPU
    unmatched_mask = gdf["cla_zone"] == ""
    if unmatched_mask.any() and SIU_SHP.exists():
        try:
            unmatched_30n = gdf.loc[unmatched_mask, ["row_idx", "geometry"]].to_crs("EPSG:25830")
            siu = gpd.read_file(SIU_SHP, bbox=tuple(unmatched_30n.total_bounds))
            if len(siu):
                c_col = next((c for c in siu.columns if c.lower() in ("clase", "clas_suelo", "etiqueta", "tipo", "denominaci", "desc_clase")), None)
                if c_col:
                    j_siu = gpd.sjoin(unmatched_30n, siu[[c_col, "geometry"]], how="left", predicate="within")
                    j_siu = j_siu.drop_duplicates(subset=["row_idx"], keep="first").set_index("row_idx")
                    siu_vals = gdf["row_idx"].map(j_siu[c_col]).fillna("").astype(str).str.strip()
                    fill_mask = unmatched_mask & (siu_vals != "")
                    gdf.loc[fill_mask, "cla_zone"] = siu_vals[fill_mask]
                    gdf.loc[fill_mask, "cla_source"] = "SIU_2025"
                    print(f"SIU fallback classified {int(fill_mask.sum())} additional Tenerife establishments")
        except Exception as exc:
            print(f"  [WARN] SIU fallback skipped: {exc}")

    # Standardize SRXX bucket + in_sr boolean
    buckets = gdf["cla_zone"].apply(normalize_sr_bucket)
    gdf["sr_bucket"] = [b[0] for b in buckets]
    gdf["in_sr"] = [b[1] for b in buckets]

    # 3. Spatial join to Protected Natural Areas (eennpp.shp)
    enp = gpd.read_file(ENP_SHP).to_crs("EPSG:4083")
    enp = enp[enp["codigo"].astype(str).str.startswith("T-")][["codigo", "nombre", "categoria", "geometry"]].copy()
    j_enp = gpd.sjoin(gdf[["row_idx", "geometry"]], enp, how="left", predicate="within")
    j_enp = j_enp.drop_duplicates(subset=["row_idx"], keep="first").set_index("row_idx")
    gdf["in_enp"] = gdf["row_idx"].map(j_enp["codigo"]).notna()
    gdf["enp_code"] = gdf["row_idx"].map(j_enp["codigo"]).fillna("")
    gdf["enp_name"] = gdf["row_idx"].map(j_enp["nombre"]).fillna("")
    gdf["enp_cat"] = gdf["row_idx"].map(j_enp["categoria"]).fillna("")

    # 4. Spatial join to Catastro parcels (12 coastal municipalities) + official CEE lookup
    parcels = load_coastal_parcels()
    if len(parcels):
        j_p = gpd.sjoin(gdf[["row_idx", "geometry"]], parcels, how="left", predicate="within")
        j_p = j_p.drop_duplicates(subset=["row_idx"], keep="first").set_index("row_idx")
        gdf["parcel_refcat"] = gdf["row_idx"].map(j_p["parcel_refcat"]).fillna("").astype(str).str.strip().str.upper()
    else:
        gdf["parcel_refcat"] = ""

    rcee = load_rcee_lookup()
    has_cee, cee_cnt, cee_rat = [], [], []
    for rc in gdf["parcel_refcat"]:
        rc14 = rc[:14]
        hits = rcee.get(rc14, []) if len(rc14) == 14 else []
        has_cee.append(len(hits) > 0)
        cee_cnt.append(len(hits))
        cee_rat.append(f"{hits[-1]['consumo']}/{hits[-1]['emision']}" if hits else "")
    gdf["has_official_cee"] = has_cee
    gdf["cee_count"] = cee_cnt
    gdf["cee_rating"] = cee_rat

    # Add quick map links
    gdf["idcan_url"] = [
        f"https://visor.grafcan.es/?svc=svcVialOrto&srid=EPSG:4326&lat={la:.6f}&lng={lo:.6f}&zoom=19&mklat={la:.6f}&mklng={lo:.6f}"
        for la, lo in zip(gdf["lat"], gdf["lon"])
    ]
    gdf["ge3d_url"] = [
        f"https://earth.google.com/web/@{la:.6f},{lo:.6f},150a,260d,35y,0h,45t,0r"
        for la, lo in zip(gdf["lat"], gdf["lon"])
    ]
    gdf = gdf.drop(columns=["row_idx"])

    # 5. Save GeoPackage layers
    if OUT_GPKG.exists():
        OUT_GPKG.unlink()
    gdf.to_file(OUT_GPKG, layer="alojamientos_novv_all", driver="GPKG")
    gdf_sr = gdf[gdf["in_sr"]].copy()
    gdf_enp = gdf[gdf["in_enp"]].copy()
    if len(gdf_sr):
        gdf_sr.to_file(OUT_GPKG, layer="alojamientos_novv_sr", driver="GPKG")
    if len(gdf_enp):
        gdf_enp.to_file(OUT_GPKG, layer="alojamientos_novv_enp", driver="GPKG")
    print(f"Saved GPKG: {OUT_GPKG} (all={len(gdf)}, in_SR={len(gdf_sr)}, in_ENP={len(gdf_enp)})")

    # 6. Write Markdown summary report
    ct = pd.crosstab(gdf["tipologia"], gdf["sr_bucket"], margins=True)
    lines = [
        "# Tenerife Extrahoteleros (non-VV) + Hoteleros Classified by Land Class (`SRXX` / `SU` / `ENP`)",
        "",
        f"Generated: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Total Tenerife establishments: **{len(gdf):,}** | On Suelo Rústico (`SR*`): **{len(gdf_sr)}** | Inside ENP: **{len(gdf_enp)}**",
        "",
        "## 1. Cross-Tabulation: Tipología × Land Class (`sr_bucket`)",
        "",
    ]
    cols = list(ct.columns)
    lines.append("| Tipología | " + " | ".join(str(c) for c in cols) + " |")
    lines.append("| :--- | " + " | ".join("---:" for _ in cols) + " |")
    for idx_name, r in ct.iterrows():
        lines.append(f"| **{idx_name}** | " + " | ".join(str(int(r[c])) for c in cols) + " |")

    lines.extend([
        "",
        "## 2. Establishments Inside Tenerife Protected Natural Areas (`in_enp = True`)",
        "",
        "| ID | Name | Tipología | Municipality | ENP | CLA Zone (`sr_bucket`) | Plazas | REFCAT | CEE |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |---:|:---|:---|",
    ])
    for _, r in gdf_enp.sort_values(["enp_name", "tipologia", "nombre"]).iterrows():
        cee_str = f"YES ({r['cee_rating']})" if r["has_official_cee"] else ("NO" if r["parcel_refcat"] else "-")
        lines.append(
            f"| `{r['est_id']}` | **{r['nombre']}** | `{r['tipologia']}` | {r['municipio']} | {r['enp_name']} | "
            f"`{r['cla_zone'] or '-'}` (`{r['sr_bucket']}`) | {r['plazas']} | `{r['parcel_refcat'] or '-'}` | {cee_str} |"
        )

    lines.extend([
        "",
        "## 3. Establishments Classified on Suelo Rústico (`in_sr = True`)",
        "",
        "| ID | Name | Tipología | Municipality | CLA Zone (`sr_bucket`) | ENP | Plazas | REFCAT | CEE |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |---:|:---|:---|",
    ])
    for _, r in gdf_sr.sort_values(["sr_bucket", "municipio", "tipologia", "nombre"]).iterrows():
        cee_str = f"YES ({r['cee_rating']})" if r["has_official_cee"] else ("NO" if r["parcel_refcat"] else "-")
        lines.append(
            f"| `{r['est_id']}` | **{r['nombre']}** | `{r['tipologia']}` | {r['municipio']} | "
            f"`{r['cla_zone']}` (`{r['sr_bucket']}`) | {r['enp_name'] or '-'} | {r['plazas']} | `{r['parcel_refcat'] or '-'}` | {cee_str} |"
        )

    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved report: {OUT_MD}")

    if args.load_postgis:
        load_to_postgis(OUT_GPKG)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
