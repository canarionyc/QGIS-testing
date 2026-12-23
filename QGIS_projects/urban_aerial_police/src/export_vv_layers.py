"""Export the 30,416 official Tenerife Viviendas Vacacionales to GeoPackage, GMP Datasets GeoJSON, and KML.

Source:
    coastal_corridor/enp_44_dossiers/canarias_vv_registry.csv

Outputs:
    coastal_corridor/Canarias_VV_Tenerife.gpkg
      - vv_tenerife_all
      - vv_coastal_sr
      - vv_tenerife_enp
    coastal_corridor/gmp_datasets/Canarias_VV_Tenerife_ENP.geojson (EPSG:4326)
    coastal_corridor/gmp_datasets/Canarias_VV_Coastal_SR.geojson (EPSG:4326)
    coastal_corridor/gmp_datasets/Canarias_VV_Tenerife_ENP.kml (EPSG:4326)
"""

from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
import xml.sax.saxutils as saxutils

import geopandas as gpd
import pandas as pd


ENP_SHP = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data\eennpp\eennpp.shp")


def write_kml(gdf_4326: gpd.GeoDataFrame, out_kml: Path) -> None:
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        "<Document>",
        "<name>Viviendas Vacacionales en EENNPP - Tenerife</name>",
        '<Style id="vv_enp"><IconStyle><color>ffed3a7c</color><scale>0.85</scale>'
        '<Icon><href>http://maps.google.com/mapfiles/kml/paddle/purple-diamond.png</href></Icon>'
        "</IconStyle></Style>",
    ]
    for _, r in gdf_4326.iterrows():
        nm = saxutils.escape(str(r.get("nombre") or r.get("id") or "VV"))
        desc = saxutils.escape(
            f"ID: {r.get('id', '')}\n"
            f"Municipio: {r.get('municipio', '')}\n"
            f"Direccion: {r.get('direccion', '')}\n"
            f"Plazas: {r.get('plazas', '')}\n"
            f"ENP: {r.get('enp_name', '')} ({r.get('enp_cat', '')})\n"
            f"Zona SR: {r.get('sr_zone', '')}"
        )
        lon, lat = float(r.geometry.x), float(r.geometry.y)
        parts.append(
            f"<Placemark><name>{nm}</name><styleUrl>#vv_enp</styleUrl>"
            f"<description>{desc}</description>"
            f"<Point><coordinates>{lon:.6f},{lat:.6f},0</coordinates></Point></Placemark>"
        )
    parts.extend(["</Document>", "</kml>"])
    out_kml.write_text("\n".join(parts), encoding="utf-8")


def main() -> int:
    cdir = Path(r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    csv_path = cdir / "enp_44_dossiers" / "canarias_vv_registry.csv"
    out_gpkg = cdir / "Canarias_VV_Tenerife.gpkg"
    gmp_dir = cdir / "gmp_datasets"
    gmp_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(csv_path, sep=";", encoding="utf-8", low_memory=False)
    df = df[df["direccion_isla_nombre"].fillna("").str.upper().str.contains("TENERIFE")].copy()
    df["latitud"] = pd.to_numeric(df["latitud"].astype(str).str.replace(",", "."), errors="coerce")
    df["longitud"] = pd.to_numeric(df["longitud"].astype(str).str.replace(",", "."), errors="coerce")
    df = df.dropna(subset=["latitud", "longitud"]).copy().reset_index(drop=True)

    vv = gpd.GeoDataFrame(
        {
            "id": df["establecimiento_id"].fillna("").astype(str).str.strip(),
            "nombre": df["establecimiento_nombre_comercial"].fillna("").astype(str).str.strip(),
            "municipio": df["direccion_municipio_nombre"].fillna("").astype(str).str.strip(),
            "localidad": df["direccion_localidad_nombre"].fillna("").astype(str).str.strip(),
            "direccion": df["direccion"].fillna("").astype(str).str.strip(),
            "cp": df["direccion_codigo_postal"].fillna("").astype(str).str.strip(),
            "plazas": pd.to_numeric(df["plazas"], errors="coerce").fillna(0).astype(int),
            "lat": df["latitud"].round(6),
            "lon": df["longitud"].round(6),
        },
        geometry=gpd.points_from_xy(df["longitud"], df["latitud"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:4083")

    # Cross with coastal 2.5 km band
    zones = gpd.read_file(cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg", layer="coastal_zones_2500m")
    j_cz = gpd.sjoin(vv[["geometry"]], zones[["codmun", "geometry"]], how="left", predicate="within")
    j_cz = j_cz[~j_cz.index.duplicated(keep="first")]
    vv["in_coastal_2500m"] = j_cz["codmun"].notna().values

    # Cross with coastal Suelo Rustico
    cla_sr = gpd.read_file(cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg", layer="cla_coastal_sr")
    j_sr = gpd.sjoin(vv[["geometry"]], cla_sr[["ETIQUETA", "geometry"]], how="left", predicate="within")
    j_sr = j_sr[~j_sr.index.duplicated(keep="first")]
    vv["in_coastal_sr"] = j_sr["ETIQUETA"].notna().values
    vv["sr_zone"] = j_sr["ETIQUETA"].fillna("").values

    # Cross with Tenerife EENNPP
    enp = gpd.read_file(ENP_SHP).to_crs("EPSG:4083")
    enp_tfe = enp[enp["codigo"].astype(str).str.startswith("T-")].copy()
    j_enp = gpd.sjoin(vv[["geometry"]], enp_tfe[["nombre", "categoria", "geometry"]].rename(columns={"nombre": "enp_name", "categoria": "enp_cat"}), how="left", predicate="within")
    j_enp = j_enp[~j_enp.index.duplicated(keep="first")]
    vv["in_enp"] = j_enp["enp_name"].notna().values
    vv["enp_name"] = j_enp["enp_name"].fillna("").values
    vv["enp_cat"] = j_enp["enp_cat"].fillna("").values

    vv_sr = vv[vv["in_coastal_sr"]].copy().reset_index(drop=True)
    vv_enp = vv[vv["in_enp"]].copy().reset_index(drop=True)

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / out_gpkg.name
        vv.to_file(tmp, layer="vv_tenerife_all", driver="GPKG")
        vv_sr.to_file(tmp, layer="vv_coastal_sr", driver="GPKG")
        vv_enp.to_file(tmp, layer="vv_tenerife_enp", driver="GPKG")
        shutil.copy2(tmp, out_gpkg)

    keep_cols = ["id", "nombre", "municipio", "direccion", "plazas", "enp_name", "enp_cat", "sr_zone", "geometry"]
    enp_4326 = vv_enp[keep_cols].to_crs("EPSG:4326")
    sr_4326 = vv_sr[keep_cols].to_crs("EPSG:4326")

    enp_gj = gmp_dir / "Canarias_VV_Tenerife_ENP.geojson"
    sr_gj = gmp_dir / "Canarias_VV_Coastal_SR.geojson"
    enp_kml = gmp_dir / "Canarias_VV_Tenerife_ENP.kml"
    enp_4326.to_file(enp_gj, driver="GeoJSON")
    sr_4326.to_file(sr_gj, driver="GeoJSON")
    write_kml(enp_4326, enp_kml)

    print("=== CANARIAS VIVIENDAS VACACIONALES (TENERIFE) ===")
    print(f"Total Tenerife: {len(vv)}")
    print(f"Inside coastal 2.5 km band: {int(vv['in_coastal_2500m'].sum())}")
    print(f"Inside coastal Suelo Rustico (SR*): {len(vv_sr)}")
    print(f"Inside Tenerife EENNPP: {len(vv_enp)}")
    if len(vv_enp):
        print("Top EENNPP with licensed VVs:", vv_enp["enp_name"].value_counts().head(15).to_dict())
    print(f"Saved GPKG: {out_gpkg}")
    print(f"Saved GMP GeoJSON: {enp_gj} ({len(enp_4326)} pts), {sr_gj} ({len(sr_4326)} pts)")
    print(f"Saved KML: {enp_kml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
