"""Stage 0 Coastal Corridor Data Downloader & Deterministic GIS Audit.

Covers the 12 Tenerife municipalities clockwise along the East -> South -> West
coastal corridor from Radazul (38032 El Rosario) to Acantilado de Los Gigantes
(38040 Santiago del Teide), clipped to a 2.5 km inland coastal band.

For each municipality (resumable / idempotent):
  1. Downloads official SITCAN OpenData SIPU planning zip and locates CLA.shp
     covering the coastal zone (auto-fallback across CKAN SIPU resources if needed).
  2. Downloads official Spanish Catastro INSPIRE Parcels (CP) + Buildings (BU)
     zips and converts them to EPSG:4083 GeoPackage (reusing existing Arona files).
  3. Runs Stage 0 deterministic audit inside the 2.5 km coastal band:
     - Suelo Rustico (SR*) buildings registered in Catastro
     - Protected Natural Area (eennpp.shp) overlaps
     - Informal parcelation hotspots (rural parcels > 3,000 m2 with >= 2 residential buildings)
  4. Saves per-municipality GeoPackage + merges all 12 into
     coastal_corridor/SouthTenerife_Coast_Stage0_Audit.gpkg.

Run with System Python 3.12:
    C:\\Python312\\python.exe src/coastal_stage0_prepare.py
"""

from __future__ import annotations

import argparse
import glob
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Optional, Tuple

import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union
from shapely.validation import make_valid


GIS_DATA_ROOT = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data")
MUNI_SHP = GIS_DATA_ROOT / "gobcan_unidades-administrativas_municipios" / "municipios.shp"
ENP_SHP = GIS_DATA_ROOT / "eennpp" / "eennpp.shp"
COAST_RAW_ROOT = GIS_DATA_ROOT / "tenerife_coast"

# Ordered clockwise from Radazul (East) -> South -> Acantilado de Los Gigantes (West)
MUNICIPALITIES: List[Dict[str, str]] = [
    {
        "codmun": "38032",
        "slug": "el_rosario",
        "name": "El Rosario",
        "ckan_slug": "planeamiento-urbanistico-de-el-rosario",
        "sipu_url": "https://opendata.sitcan.es/dataset/5b47c1d0-2c81-4d74-aeab-b652d941fa72/resource/695ad088-6fdd-4d89-b7e9-c0c1661c78f4/download/181291-nnss-ero-sipu.zip",
    },
    {
        "codmun": "38011",
        "slug": "candelaria",
        "name": "Candelaria",
        "ckan_slug": "planeamiento-urbanistico-de-candelaria",
        "sipu_url": "https://opendata.sitcan.es/dataset/194dd3ae-85c4-4a2e-8218-df746bce5925/resource/4545ef85-2193-4e39-8b7a-e493db77537e/download/070510-pgo-ad-aplotcenc-itpu-sipu.zip",
    },
    {
        "codmun": "38004",
        "slug": "arafo",
        "name": "Arafo",
        "ckan_slug": "planeamiento-urbanistico-de-arafo",
        "sipu_url": "https://opendata.sitcan.es/dataset/4c4c1d76-f2d5-4928-8c72-003c67877f71/resource/c15d9c26-50ca-40dc-9f1d-78f7f6309a90/download/050331_pgo_ad_itpu-130411-251002-sipu.zip",
    },
    {
        "codmun": "38020",
        "slug": "guimar",
        "name": "Guimar",
        "ckan_slug": "planeamiento-urbanistico-de-guimar",
        "sipu_url": "https://opendata.sitcan.es/dataset/0c319c74-c882-44e7-b068-60c83cc172f6/resource/f1a6bb0d-21af-4e70-ab5e-22fb679b40d7/download/370b94a4-343f-3341-988c-84076d35a87c.zip",
    },
    {
        "codmun": "38012",
        "slug": "fasnia",
        "name": "Fasnia",
        "ckan_slug": "planeamiento-urbanistico-de-fasnia",
        "sipu_url": "https://opendata.sitcan.es/dataset/4b6975fb-812d-4545-9503-cf086545e60e/resource/7aedee38-1594-40e1-9791-a69e2a379518/download/110513-pgo-fasnia-ad-itpu-130308-200401-sipu.zip",
    },
    {
        "codmun": "38005",
        "slug": "arico",
        "name": "Arico",
        "ckan_slug": "planeamiento-urbanistico-de-arico",
        "sipu_url": "https://opendata.sitcan.es/dataset/e2e50d6c-1f6a-4ebe-b9f3-2b448e59b044/resource/3957d8e5-4b3d-45a8-bdca-b87a5c0624b9/download/980121_nnss_arico_ad_itpu_130416_230316_sipu.zip",
    },
    {
        "codmun": "38017",
        "slug": "granadilla_de_abona",
        "name": "Granadilla de Abona",
        "ckan_slug": "planeamiento-urbanistico-de-granadilla-de-abona",
        "sipu_url": "https://opendata.sitcan.es/dataset/f24d993f-bbaf-46e2-abd2-d7e2d7056fb6/resource/3560b7db-b0a5-428d-b49b-7d53954679ee/download/050429_pgo_granadilla_adparc_itpu_260831_sipu.zip",
    },
    {
        "codmun": "38035",
        "slug": "san_miguel_de_abona",
        "name": "San Miguel de Abona",
        "ckan_slug": "planeamiento-urbanistico-de-san-miguel-de-abona",
        "sipu_url": "https://opendata.sitcan.es/dataset/e388f1f5-1628-4820-9089-fc7e60d88635/resource/e98b1b11-03ac-42e6-aeb6-989e712d8ae4/download/251230-pgo-sma-260109-260109-sipu_v02.zip",
    },
    {
        "codmun": "38006",
        "slug": "arona",
        "name": "Arona",
        "ckan_slug": "planeamiento-urbanistico-de-arona",
        "sipu_url": "https://opendata.sitcan.es/dataset/030ba970-d790-4aff-858e-99811ffe3b47/resource/7a3c50e5-34e6-4d5d-955a-5cae8b81340b/download/940609_pgo_ad_itpu-160906-221104-sipu_v02.zip",
        "local_cla": str(GIS_DATA_ROOT / "Arona" / "940609_pgo_ad_itpu-160906-221104-sipu_v02" / "02SIST" / "CLA.shp"),
        "local_catastro": str(GIS_DATA_ROOT / "Arona" / "Catastro" / "Arona_Catastro_4083.gpkg"),
    },
    {
        "codmun": "38001",
        "slug": "adeje",
        "name": "Adeje",
        "ckan_slug": "planeamiento-urbanistico-de-adeje",
        "sipu_url": "https://opendata.sitcan.es/dataset/0cf0712b-5011-4c48-a1f5-e7171038af93/resource/e22478bd-50a5-4f4d-8fb2-0e333bc946c2/download/080902_pgo_ad_itpu-130614-240529-sipu.zip",
    },
    {
        "codmun": "38019",
        "slug": "guia_de_isora",
        "name": "Guia de Isora",
        "ckan_slug": "planeamiento-urbanistico-de-guia-de-isora",
        "sipu_url": "https://opendata.sitcan.es/dataset/5d0a9cc9-40d7-409f-b2fb-e802d9eb6e88/resource/f7826819-38d8-4ca7-82af-ae408a94ba97/download/091223-pgo-ad-itpu-141023-141023-sipu.zip",
    },
    {
        "codmun": "38040",
        "slug": "santiago_del_teide",
        "name": "Santiago del Teide",
        "ckan_slug": "planeamiento-urbanistico-de-santiago-del-teide",
        "sipu_url": "https://opendata.sitcan.es/dataset/a320349a-86a5-4111-8f3c-4cac444efaa3/resource/7104c188-efa1-492a-ad6d-f2ef8ffc8ae0/download/050826-pgo-ste-sipu.zip",
    },
]

OGR2OGR = r"C:\OSGeo4W\bin\ogr2ogr.exe"


def _safe_url(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    safe_path = urllib.parse.quote(p.path, safe="/:%@!$&'()*+,;=-._~")
    safe_query = urllib.parse.quote(p.query, safe="=&:%+/?-._~")
    return urllib.parse.urlunsplit((p.scheme, p.netloc, safe_path, safe_query, p.fragment))


def download_file(url: str, dest: Path, retries: int = 3, timeout_s: int = 90) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1024:
        return dest
    req_url = _safe_url(url)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(req_url, headers={"User-Agent": "Mozilla/5.0 (academic GIS)"})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp, open(tmp, "wb") as out:
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    out.write(chunk)
            if tmp.stat().st_size < 512:
                raise RuntimeError(f"Downloaded file too small ({tmp.stat().st_size} bytes): {url}")
            os.replace(tmp, dest)
            return dest
        except Exception as exc:
            last_err = exc
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
            if attempt < retries:
                time.sleep(2.0 * attempt)
    raise RuntimeError(f"Download failed for {url}: {last_err}")


def fetch_catastro_atom_urls(codmuns: List[str]) -> Dict[str, Dict[str, str]]:
    out: Dict[str, Dict[str, str]] = {c: {} for c in codmuns}
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for kind, feed_url in [
        ("BU", "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/38/ES.SDGC.BU.atom_38.xml"),
        ("CP", "https://www.catastro.hacienda.gob.es/INSPIRE/CadastralParcels/38/ES.SDGC.CP.atom_38.xml"),
    ]:
        req = urllib.request.Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            root = ET.fromstring(resp.read().decode("utf-8", errors="ignore"))
        for entry in root.findall("a:entry", ns):
            title = entry.findtext("a:title", "", ns)
            href = ""
            for link in entry.findall("a:link", ns):
                h = link.attrib.get("href", "")
                if h.lower().endswith(".zip"):
                    href = h
                    break
            if not href:
                continue
            for c in codmuns:
                if c in title or c in href:
                    out[c][kind] = href
                    break
    return out


def extract_zip_safe(zip_path: Path, extract_dir: Path) -> None:
    marker = extract_dir / ".extracted_ok"
    if marker.exists():
        return
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    marker.write_text("ok", encoding="utf-8")


def find_cla_shapefile(root_dir: Path) -> Optional[Path]:
    cands = []
    for p in root_dir.rglob("*.shp"):
        stem = p.stem.upper()
        if stem == "CLA" or stem.startswith("CLA_") or stem.endswith("_CLA") or "CLASIF" in stem:
            score = 0 if stem == "CLA" else 1
            if "02SIST" in str(p).upper() or "SIST" in str(p).upper():
                score -= 1
            cands.append((score, -p.stat().st_size, p))
    if not cands:
        return None
    cands.sort()
    return cands[0][2]


def load_and_standardize_cla(cla_path: Path, target_crs: str = "EPSG:4083") -> gpd.GeoDataFrame:
    gdf = gpd.read_file(cla_path)
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:32628")
    gdf = gdf.to_crs(target_crs)
    gdf["geometry"] = gdf.geometry.apply(lambda g: make_valid(g) if g is not None and not g.is_empty else g)
    gdf = gdf[gdf.geometry.notna() & (~gdf.geometry.is_empty)].copy()

    cols_up = {c.upper(): c for c in gdf.columns}
    et_col = None
    for cand in ["ETIQUETA", "ETIPLAN", "COD_CLA", "CLASIF", "CLASE", "TIPO", "CODIGO"]:
        if cand in cols_up:
            et_col = cols_up[cand]
            break
    txt_col = None
    for cand in ["TXTPLAN", "TEXTO", "DENOM", "DESCRIP", "NOMBRE"]:
        if cand in cols_up:
            txt_col = cols_up[cand]
            break

    if et_col is None:
        raise RuntimeError(f"Could not find classification column in {cla_path}: {list(gdf.columns)}")

    gdf["ETIQUETA"] = gdf[et_col].fillna("").astype(str).str.strip()
    if txt_col is not None:
        gdf["TXTPLAN"] = gdf[txt_col].fillna("").astype(str).str.strip()
    else:
        gdf["TXTPLAN"] = gdf["ETIQUETA"]

    # Normalize older SNU / Suelo No Urbanizable labels to SR if ETIQUETA is absent/non-SR
    def norm_etiq(row):
        e = row["ETIQUETA"].upper()
        t = row["TXTPLAN"].upper()
        if e.startswith(("SR", "SU", "SUC", "SUNC", "SUS", "SUNS")):
            return row["ETIQUETA"]
        if "RUSTIC" in t or "NO URBANIZABLE" in t or e.startswith("SNU"):
            return "SR_" + (e if e else "GEN")
        return row["ETIQUETA"] or "OTRO"

    gdf["ETIQUETA"] = gdf.apply(norm_etiq, axis=1)
    return gdf[["ETIQUETA", "TXTPLAN", "geometry"]].copy()


def resolve_municipality_cla(
    muni: Dict[str, str],
    muni_raw_dir: Path,
    coastal_poly_4083,
) -> Tuple[gpd.GeoDataFrame, str]:
    if muni.get("local_cla") and Path(muni["local_cla"]).exists():
        cla = load_and_standardize_cla(Path(muni["local_cla"]))
        return cla, muni["local_cla"]

    sipu_dir = muni_raw_dir / "sipu"
    sipu_dir.mkdir(parents=True, exist_ok=True)
    primary_zip = sipu_dir / "primary_sipu.zip"
    download_file(muni["sipu_url"], primary_zip)
    extract_dir = sipu_dir / "primary_extracted"
    extract_zip_safe(primary_zip, extract_dir)
    cla_path = find_cla_shapefile(extract_dir)

    best_cla = None
    best_src = ""
    best_cov = 0.0
    coastal_area = max(float(coastal_poly_4083.area), 1.0)

    if cla_path is not None:
        cla = load_and_standardize_cla(cla_path)
        cov = float(cla.geometry.intersection(coastal_poly_4083).area.sum()) / coastal_area
        best_cla, best_src, best_cov = cla, str(cla_path), cov

    # Fallback: if primary zip didn't cover >= 60% of coastal zone, inspect other CKAN SIPU zips
    if best_cov < 0.60:
        print(f"    Primary SIPU coastal coverage={best_cov*100:.1f}% < 60%, checking CKAN fallback SIPU zips...")
        ckan_url = f"https://opendata.sitcan.es/api/3/action/package_show?id={muni['ckan_slug']}"
        with urllib.request.urlopen(urllib.request.Request(ckan_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as resp:
            pkg = json.loads(resp.read().decode("utf-8"))
        cands = []
        for res in pkg["result"]["resources"]:
            u = res.get("url", "")
            n = (res.get("name", "") + " " + u).lower()
            if not u.lower().endswith(".zip") or "/fip/" in u.lower():
                continue
            if any(k in n for k in ["pgo", "pgou", "nnss", "adaptaci", "normas subsidiarias", "texto refundido"]):
                if u != muni["sipu_url"]:
                    cands.append((res.get("name", ""), u))
        for idx, (rname, rurl) in enumerate(cands[:6], start=1):
            try:
                zpath = sipu_dir / f"fallback_{idx}.zip"
                download_file(rurl, zpath, retries=2, timeout_s=60)
                edir = sipu_dir / f"fallback_{idx}_extracted"
                extract_zip_safe(zpath, edir)
                cpath = find_cla_shapefile(edir)
                if cpath is None:
                    continue
                cla_fb = load_and_standardize_cla(cpath)
                cov_fb = float(cla_fb.geometry.intersection(coastal_poly_4083).area.sum()) / coastal_area
                print(f"      Fallback #{idx} ({rname[:55]}): coverage={cov_fb*100:.1f}%")
                if cov_fb > best_cov:
                    best_cla, best_src, best_cov = cla_fb, str(cpath), cov_fb
                if best_cov >= 0.85:
                    break
            except Exception as exc:
                print(f"      Fallback #{idx} skipped: {exc}")

    if best_cla is None:
        raise RuntimeError(f"No CLA shapefile found for {muni['codmun']} {muni['name']}")
    print(f"    Selected CLA ({best_cov*100:.1f}% coastal cov): {best_src}")
    return best_cla, best_src


def ensure_catastro_gpkg(
    muni: Dict[str, str],
    muni_raw_dir: Path,
    atom_urls: Dict[str, str],
) -> Path:
    if muni.get("local_catastro") and Path(muni["local_catastro"]).exists():
        return Path(muni["local_catastro"])

    cat_dir = muni_raw_dir / "catastro"
    cat_dir.mkdir(parents=True, exist_ok=True)
    gpkg = cat_dir / f"{muni['slug']}_Catastro_4083.gpkg"
    if gpkg.exists() and gpkg.stat().st_size > 10000:
        return gpkg

    bu_zip = cat_dir / f"A.ES.SDGC.BU.{muni['codmun']}.zip"
    cp_zip = cat_dir / f"A.ES.SDGC.CP.{muni['codmun']}.zip"
    download_file(atom_urls["BU"], bu_zip)
    download_file(atom_urls["CP"], cp_zip)

    bu_ext = cat_dir / "bu_gml"
    cp_ext = cat_dir / "cp_gml"
    extract_zip_safe(bu_zip, bu_ext)
    extract_zip_safe(cp_zip, cp_ext)

    bu_gml = next(bu_ext.rglob("*building.gml"), None)
    cp_gml = next(cp_ext.rglob("*cadastralparcel.gml"), None)
    if bu_gml is None or cp_gml is None:
        raise RuntimeError(f"Missing building/parcel GML for {muni['codmun']} in {cat_dir}")

    os.environ["GML_DOWNLOAD_WFS_SCHEMA"] = "NO"
    os.environ["GML_SKIP_RESOLVE_ELEMS"] = "ALL"

    gb = gpd.read_file(bu_gml, layer="Building").to_crs("EPSG:4083")
    gp = gpd.read_file(cp_gml, layer="CadastralParcel").to_crs("EPSG:4083")

    # Keep clean scalar columns so GeoPackage writes cleanly in <1s
    bu_keep = [c for c in ["reference", "localId", "currentUse", "conditionOfConstruction", "beginning", "value", "numberOfFloorsAboveGround", "geometry"] if c in gb.columns]
    cp_keep = [c for c in ["nationalCadastralReference", "localId", "label", "areaValue", "geometry"] if c in gp.columns]
    gb = gb[bu_keep].copy()
    gp = gp[cp_keep].copy()
    for df in (gb, gp):
        for col in df.columns:
            if col == "geometry":
                continue
            if df[col].dtype == object:
                df[col] = df[col].apply(lambda x: "" if x is None else (",".join(map(str, x)) if isinstance(x, (list, tuple)) else str(x)))

    # Write SQLite GPKG on local SSD temp first (avoids Google Drive FUSE SQLite locks)
    with tempfile.TemporaryDirectory(prefix="cat_gpkg_") as td:
        local_gpkg = Path(td) / gpkg.name
        gb.to_file(local_gpkg, layer="buildings", driver="GPKG")
        gp.to_file(local_gpkg, layer="cadastral_parcels", driver="GPKG")
        tmp_dst = gpkg.with_suffix(".copytmp.gpkg")
        shutil.copy2(local_gpkg, tmp_dst)
        os.replace(tmp_dst, gpkg)
    # Clean up any leftover ogr2ogr temp files
    for stale in cat_dir.glob("*.tmp.gpkg*"):
        try:
            stale.unlink()
        except OSError:
            pass
    return gpkg


import re


def _parse_construction_year(val) -> Optional[int]:
    if val is None:
        return None
    s = str(val).strip()
    m = re.search(r"((?:17|18|19|20)\d{2})", s)
    if not m:
        return None
    yr = int(m.group(1))
    return yr if 1700 <= yr <= 2030 else None


def _classify_era(year: Optional[int]) -> str:
    if year is None:
        return "unknown"
    if year < 1994:
        return "pre_1994"
    if year < 2017:
        return "1994_2016"
    return "post_2017"


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare planning + Catastro + Stage 0 audits for 12 coastal municipalities.")
    parser.add_argument("--out-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    parser.add_argument("--coast-buffer-m", type=float, default=2500.0)
    parser.add_argument("--codmuns", default="", help="Optional comma-separated subset of codmuns.")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    t0 = time.time()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    COAST_RAW_ROOT.mkdir(parents=True, exist_ok=True)

    sel_codes = [x.strip() for x in args.codmuns.split(",") if x.strip()]
    munis = [m for m in MUNICIPALITIES if (not sel_codes or m["codmun"] in sel_codes)]
    print(f"=== Stage 0 Coastal Corridor Prepare | {len(munis)} municipalities | buffer={args.coast_buffer_m:.0f} m ===")

    # 1. Build 2.5 km coastal band from Tenerife outer coastline
    muni_gdf = gpd.read_file(MUNI_SHP)
    tf = muni_gdf[muni_gdf["isla"].str.upper() == "TENERIFE"].copy()
    coastline = unary_union(tf.geometry).boundary
    coast_band_32628 = coastline.buffer(args.coast_buffer_m)

    enp_gdf = gpd.read_file(ENP_SHP).to_crs("EPSG:4083")
    enp_cols = [c for c in enp_gdf.columns if c != "geometry"]
    enp_name_col = next((c for c in enp_cols if any(k in c.lower() for k in ["nombre", "denom", "name", "espacio"])), enp_cols[0])
    enp_cat_col = next((c for c in enp_cols if any(k in c.lower() for k in ["categ", "tipo", "figura"])), enp_name_col)
    enp_clean = enp_gdf[[enp_name_col, enp_cat_col, "geometry"]].rename(
        columns={enp_name_col: "enp_name", enp_cat_col: "enp_cat"}
    ).copy()
    enp_clean["geometry"] = enp_clean.geometry.apply(lambda g: make_valid(g) if g is not None else g)

    # 2. Fetch Catastro INSPIRE ATOM URLs once
    need_atom = [m["codmun"] for m in munis if not m.get("local_catastro")]
    atom_map = fetch_catastro_atom_urls(need_atom) if need_atom else {}

    all_zones = []
    all_sr = []
    all_sr_blds = []
    all_inf_parc = []
    summary_rows = []

    for idx, muni in enumerate(munis, start=1):
        tm = time.time()
        code = muni["codmun"]
        slug = muni["slug"]
        mname = muni["name"]
        print(f"\n[{idx}/{len(munis)}] {code} {mname} ...")

        row_m = tf[tf["codmun"].astype(str) == code].iloc[0]
        cz_32628 = make_valid(row_m.geometry.intersection(coast_band_32628))
        cz_gdf_4083 = gpd.GeoDataFrame(
            [{"codmun": code, "slug": slug, "municipio": mname, "coastal_km2": round(cz_32628.area / 1e6, 2)}],
            geometry=[cz_32628],
            crs=tf.crs,
        ).to_crs("EPSG:4083")
        cz_poly_4083 = cz_gdf_4083.geometry.iloc[0]

        muni_raw_dir = COAST_RAW_ROOT / f"{code}_{slug}"
        muni_stage0_gpkg = out_dir / f"{code}_{slug}_stage0.gpkg"
        muni_meta_json = out_dir / f"{code}_{slug}_stage0_meta.json"

        # Resolve planning & Catastro (cached on disk)
        cla_full, cla_src = resolve_municipality_cla(muni, muni_raw_dir, cz_poly_4083)
        cat_gpkg = ensure_catastro_gpkg(muni, muni_raw_dir, atom_map.get(code, {}))

        if muni_stage0_gpkg.exists() and muni_meta_json.exists() and not args.force:
            print(f"    Reusing existing {muni_stage0_gpkg.name}")
            stat = json.loads(muni_meta_json.read_text(encoding="utf-8"))
            summary_rows.append(stat)
            all_zones.append(gpd.read_file(muni_stage0_gpkg, layer="coastal_zone"))
            sr_c = gpd.read_file(muni_stage0_gpkg, layer="sr_coastal")
            if len(sr_c):
                all_sr.append(sr_c)
            sb = gpd.read_file(muni_stage0_gpkg, layer="sr_buildings_flagged")
            if len(sb):
                all_sr_blds.append(sb)
            ip = gpd.read_file(muni_stage0_gpkg, layer="informal_parcelations")
            if len(ip):
                all_inf_parc.append(ip)
            continue

        # Clip CLA to coastal zone
        cla_c = gpd.clip(cla_full, cz_gdf_4083)
        cla_c = cla_c[cla_c.geometry.notna() & (~cla_c.geometry.is_empty)].copy()
        cla_c["codmun"] = code
        cla_c["municipio"] = mname

        sr_c = cla_c[cla_c["ETIQUETA"].str.upper().str.startswith("SR")].copy()
        sr_km2 = round(float(sr_c.geometry.area.sum()) / 1e6, 2)

        # Load Catastro buildings & parcels intersecting coastal zone
        bbox = tuple(cz_poly_4083.bounds)
        bld = gpd.read_file(cat_gpkg, layer="buildings", bbox=bbox).to_crs("EPSG:4083")
        bld = bld[bld.geometry.intersects(cz_poly_4083)].copy()
        parc = gpd.read_file(cat_gpkg, layer="cadastral_parcels", bbox=bbox).to_crs("EPSG:4083")
        parc = parc[parc.geometry.intersects(cz_poly_4083)].copy()

        # Standardize building fields
        if "reference" not in bld.columns:
            ref_c = next((c for c in bld.columns if "ref" in c.lower() or "localid" in c.lower()), None)
            bld["reference"] = bld[ref_c].astype(str) if ref_c else ""
        if "currentUse" not in bld.columns:
            use_c = next((c for c in bld.columns if "use" in c.lower()), None)
            bld["currentUse"] = bld[use_c].astype(str) if use_c else ""
        bld["area_m2"] = bld.geometry.area.round(1)
        bld["construction_year"] = (
            bld["beginning"].apply(_parse_construction_year)
            if "beginning" in bld.columns
            else None
        )
        bld["official_area_m2"] = (
            pd.to_numeric(bld["value"], errors="coerce").round(1)
            if "value" in bld.columns
            else None
        )
        bld["era_band"] = bld["construction_year"].apply(_classify_era)
        bld["codmun"] = code
        bld["municipio"] = mname

        # Standardize parcel fields
        if "nationalCadastralReference" not in parc.columns:
            rc_c = next((c for c in parc.columns if "ref" in c.lower() or "localid" in c.lower()), None)
            parc["nationalCadastralReference"] = parc[rc_c].astype(str) if rc_c else ""
        if "areaValue" not in parc.columns:
            parc["areaValue"] = parc.geometry.area.round(1)
        else:
            parc["areaValue"] = pd.to_numeric(parc["areaValue"], errors="coerce").fillna(parc.geometry.area).round(1)

        # Cross buildings with SR* (centroid inside SR*)
        if len(bld) > 0 and len(sr_c) > 0:
            bld_pts = bld.copy()
            bld_pts["geometry"] = bld_pts.geometry.representative_point()
            j_sr = gpd.sjoin(bld_pts[["reference", "geometry"]], sr_c[["ETIQUETA", "TXTPLAN", "geometry"]], how="inner", predicate="within")
            j_sr = j_sr[~j_sr.index.duplicated(keep="first")]
            sr_blds = bld.loc[
                j_sr.index,
                ["codmun", "municipio", "reference", "currentUse", "area_m2", "construction_year", "official_area_m2", "era_band", "geometry"],
            ].copy()
            sr_blds["ETIQUETA"] = j_sr["ETIQUETA"].values
            sr_blds["TXTPLAN"] = j_sr["TXTPLAN"].values
        else:
            sr_blds = gpd.GeoDataFrame(
                columns=["codmun", "municipio", "reference", "currentUse", "area_m2", "construction_year", "official_area_m2", "era_band", "ETIQUETA", "TXTPLAN", "geometry"],
                crs="EPSG:4083",
            )

        # Join ENP (Protected Natural Areas) onto sr_blds
        if len(sr_blds) > 0:
            enp_local = enp_clean[enp_clean.geometry.intersects(cz_poly_4083)]
            if len(enp_local) > 0:
                sp = sr_blds.copy()
                sp["geometry"] = sp.geometry.representative_point()
                j_enp = gpd.sjoin(sp[["geometry"]], enp_local[["enp_name", "enp_cat", "geometry"]], how="left", predicate="within")
                j_enp = j_enp[~j_enp.index.duplicated(keep="first")]
                sr_blds["enp_name"] = j_enp["enp_name"].fillna("").values
                sr_blds["enp_cat"] = j_enp["enp_cat"].fillna("").values
            else:
                sr_blds["enp_name"] = ""
                sr_blds["enp_cat"] = ""
        else:
            sr_blds["enp_name"] = []
            sr_blds["enp_cat"] = []

        # Informal parcelation hotspots: rural parcels > 3,000 m2 with >= 2 residential buildings in SR*
        res_sr = sr_blds[sr_blds["currentUse"].fillna("").str.contains("residential", case=False)].copy()
        if len(res_sr) > 0 and len(parc) > 0:
            big_parc = parc[parc["areaValue"] > 3000.0][["nationalCadastralReference", "areaValue", "geometry"]].copy()
            if len(big_parc) > 0:
                rp = res_sr.copy()
                rp["geometry"] = rp.geometry.representative_point()
                jp = gpd.sjoin(rp[["reference", "area_m2", "ETIQUETA", "geometry"]], big_parc, how="inner", predicate="within")
                grp = jp.groupby("nationalCadastralReference").agg(
                    n_res_blds=("reference", "count"),
                    total_bld_m2=("area_m2", "sum"),
                    ETIQUETA=("ETIQUETA", "first"),
                )
                hot = grp[grp["n_res_blds"] >= 2].reset_index()
                inf_parc = big_parc.merge(hot, on="nationalCadastralReference", how="inner")
                inf_parc["codmun"] = code
                inf_parc["municipio"] = mname
                inf_parc["total_bld_m2"] = inf_parc["total_bld_m2"].round(1)
            else:
                inf_parc = gpd.GeoDataFrame(
                    columns=["codmun", "municipio", "nationalCadastralReference", "areaValue", "n_res_blds", "total_bld_m2", "ETIQUETA", "geometry"],
                    crs="EPSG:4083",
                )
        else:
            inf_parc = gpd.GeoDataFrame(
                columns=["codmun", "municipio", "nationalCadastralReference", "areaValue", "n_res_blds", "total_bld_m2", "ETIQUETA", "geometry"],
                crs="EPSG:4083",
            )

        # Save per-municipality Stage 0 GPKG
        if muni_stage0_gpkg.exists():
            muni_stage0_gpkg.unlink()
        cz_gdf_4083.to_file(muni_stage0_gpkg, layer="coastal_zone", driver="GPKG")
        cla_c.to_file(muni_stage0_gpkg, layer="cla_coastal", driver="GPKG")
        if len(sr_c):
            sr_c.to_file(muni_stage0_gpkg, layer="sr_coastal", driver="GPKG")
        else:
            gpd.GeoDataFrame(columns=["codmun", "municipio", "ETIQUETA", "TXTPLAN", "geometry"], crs="EPSG:4083").to_file(
                muni_stage0_gpkg, layer="sr_coastal", driver="GPKG"
            )
        sr_blds.to_file(muni_stage0_gpkg, layer="sr_buildings_flagged", driver="GPKG")
        inf_parc.to_file(muni_stage0_gpkg, layer="informal_parcelations", driver="GPKG")

        n_sr_b = len(sr_blds)
        n_sr_res = int(sr_blds["currentUse"].fillna("").str.contains("residential", case=False).sum()) if n_sr_b else 0
        n_enp_b = int((sr_blds["enp_name"].fillna("") != "").sum()) if n_sr_b else 0
        stat = {
            "codmun": code,
            "slug": slug,
            "municipio": mname,
            "coastal_km2": float(cz_gdf_4083["coastal_km2"].iloc[0]),
            "sr_coastal_km2": sr_km2,
            "catastro_coastal_buildings": int(len(bld)),
            "sr_buildings": n_sr_b,
            "sr_residential": n_sr_res,
            "enp_buildings": n_enp_b,
            "informal_parcelations": int(len(inf_parc)),
            "cla_source": cla_src,
            "catastro_gpkg": str(cat_gpkg),
            "stage0_gpkg": str(muni_stage0_gpkg),
            "elapsed_s": round(time.time() - tm, 1),
        }
        muni_meta_json.write_text(json.dumps(stat, ensure_ascii=False, indent=2), encoding="utf-8")
        summary_rows.append(stat)
        all_zones.append(cz_gdf_4083)
        if len(sr_c):
            all_sr.append(sr_c)
        if len(sr_blds):
            all_sr_blds.append(sr_blds)
        if len(inf_parc):
            all_inf_parc.append(inf_parc)
        print(
            f"    DONE in {stat['elapsed_s']}s | coastal={stat['coastal_km2']} km2 | SR={sr_km2} km2 | "
            f"SR_blds={n_sr_b} (res={n_sr_res}, ENP={n_enp_b}) | informal_parc={len(inf_parc)}"
        )

    # Merge master Stage 0 GPKG
    master_gpkg = out_dir / "SouthTenerife_Coast_Stage0_Audit.gpkg"
    if master_gpkg.exists():
        master_gpkg.unlink()
    if all_zones:
        pd.concat(all_zones, ignore_index=True).to_file(master_gpkg, layer="coastal_zones_2500m", driver="GPKG")
    if all_sr:
        pd.concat(all_sr, ignore_index=True).to_file(master_gpkg, layer="cla_coastal_sr", driver="GPKG")
    if all_sr_blds:
        pd.concat(all_sr_blds, ignore_index=True).to_file(master_gpkg, layer="sr_buildings_flagged", driver="GPKG")
    if all_inf_parc:
        pd.concat(all_inf_parc, ignore_index=True).to_file(master_gpkg, layer="informal_parcelations", driver="GPKG")

    summary_path = out_dir / "stage0_summary.json"
    summary_path.write_text(json.dumps(summary_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== STAGE 0 CORRIDOR SUMMARY ({len(summary_rows)} munis, {time.time()-t0:.1f}s) ===")
    tot_c = sum(r["coastal_km2"] for r in summary_rows)
    tot_sr = sum(r["sr_coastal_km2"] for r in summary_rows)
    tot_b = sum(r["sr_buildings"] for r in summary_rows)
    tot_r = sum(r["sr_residential"] for r in summary_rows)
    tot_e = sum(r["enp_buildings"] for r in summary_rows)
    tot_i = sum(r["informal_parcelations"] for r in summary_rows)
    for r in summary_rows:
        print(
            f"  {r['codmun']} {r['municipio']:20s} | coast={r['coastal_km2']:4.1f} km2 | SR={r['sr_coastal_km2']:4.1f} km2 | "
            f"SR_blds={r['sr_buildings']:4d} (res={r['sr_residential']:4d}, ENP={r['enp_buildings']:3d}) | inf_parc={r['informal_parcelations']:3d}"
        )
    print(f"  TOTAL                     | coast={tot_c:5.1f} km2 | SR={tot_sr:5.1f} km2 | SR_blds={tot_b:5d} (res={tot_r:5d}, ENP={tot_e:4d}) | inf_parc={tot_i:3d}")
    print(f"Master Stage 0 GeoPackage: {master_gpkg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
