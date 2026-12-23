"""Backfill Catastro construction_year, official_area_m2, and era_band across coastal outputs.

Reads `beginning` and `value` from all 12 municipal Catastro GeoPackages
listed in coastal_corridor/stage0_summary.json and updates atomically:
  1. SouthTenerife_Coast_Stage0_Audit.gpkg (layer sr_buildings_flagged)
  2. SouthTenerife_Coast_AgriPool_Audit.gpkg (layer agri_with_pool_25m)
  3. SouthTenerife_Coast_Stage3_VLM.gpkg (layer vlm_gemini_enp_p90 -> parent_construction_year, parent_era_band)
Also regenerates SouthTenerife_Coast_AgriPool_Report.md with the Built column.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from typing import Dict, Optional, Tuple

import geopandas as gpd
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from coastal_scan_agri_pools import write_report as write_agripool_report  # noqa: E402


def parse_construction_year(val) -> Optional[int]:
    if val is None:
        return None
    s = str(val).strip()
    m = re.search(r"((?:17|18|19|20)\d{2})", s)
    if not m:
        return None
    yr = int(m.group(1))
    return yr if 1700 <= yr <= 2030 else None


def classify_era(year: Optional[int]) -> str:
    if year is None:
        return "unknown"
    if year < 1994:
        return "pre_1994"
    if year < 2017:
        return "1994_2016"
    return "post_2017"


def _fmt_num(val) -> Optional[float]:
    num = pd.to_numeric(val, errors="coerce")
    return None if pd.isna(num) else round(float(num), 1)


def main() -> int:
    t0 = time.time()
    cdir = Path(r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    s0_summary = json.loads((cdir / "stage0_summary.json").read_text(encoding="utf-8"))

    by_muni_ref: Dict[Tuple[str, str], Tuple[Optional[int], Optional[float], str]] = {}
    by_ref: Dict[str, Tuple[Optional[int], Optional[float], str]] = {}

    for m in s0_summary:
        code = str(m["codmun"])
        cat_gpkg = m["catastro_gpkg"]
        df = gpd.read_file(cat_gpkg, layer="buildings", ignore_geometry=True)
        cols = [c for c in ("reference", "beginning", "value") if c in df.columns]
        if "reference" not in cols:
            continue
        for _, row in df[cols].iterrows():
            ref = str(row.get("reference") or "").strip()
            if not ref:
                continue
            yr = parse_construction_year(row.get("beginning")) if "beginning" in cols else None
            off_area = _fmt_num(row.get("value")) if "value" in cols else None
            era = classify_era(yr)
            rec = (yr, off_area, era)
            by_muni_ref[(code, ref)] = rec
            if ref not in by_ref or (by_ref[ref][0] is None and yr is not None):
                by_ref[ref] = rec

    print(f"Loaded construction-year lookup: {len(by_muni_ref)} (codmun, ref) rows | {len(by_ref)} unique refs")

    def lookup(code: str, ref: str) -> Tuple[Optional[int], Optional[float], str]:
        rec = by_muni_ref.get((str(code).strip(), str(ref).strip()))
        if rec is not None:
            return rec
        return by_ref.get(str(ref).strip(), (None, None, "unknown"))

    # 1. Stage 0 Audit GPKG
    s0_gpkg = cdir / "SouthTenerife_Coast_Stage0_Audit.gpkg"
    zones = gpd.read_file(s0_gpkg, layer="coastal_zones_2500m")
    cla_sr = gpd.read_file(s0_gpkg, layer="cla_coastal_sr")
    sr_blds = gpd.read_file(s0_gpkg, layer="sr_buildings_flagged")
    inf_parc = gpd.read_file(s0_gpkg, layer="informal_parcelations")

    res_s0 = [lookup(r["codmun"], r["reference"]) for _, r in sr_blds.iterrows()]
    sr_blds["construction_year"] = pd.array([x[0] for x in res_s0], dtype="Int64")
    sr_blds["official_area_m2"] = [x[1] for x in res_s0]
    sr_blds["era_band"] = [x[2] for x in res_s0]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / s0_gpkg.name
        zones.to_file(tmp, layer="coastal_zones_2500m", driver="GPKG")
        cla_sr.to_file(tmp, layer="cla_coastal_sr", driver="GPKG")
        sr_blds.to_file(tmp, layer="sr_buildings_flagged", driver="GPKG")
        inf_parc.to_file(tmp, layer="informal_parcelations", driver="GPKG")
        shutil.copy2(tmp, s0_gpkg)
    print(f"Stage 0 sr_buildings_flagged: {int(sr_blds['construction_year'].notna().sum())}/{len(sr_blds)} with year")
    print("  Stage 0 era_band:", sr_blds["era_band"].value_counts().to_dict())

    # 2. AgriPool Audit GPKG
    ap_gpkg = cdir / "SouthTenerife_Coast_AgriPool_Audit.gpkg"
    flagged = gpd.read_file(ap_gpkg, layer="agri_with_pool_25m")
    pools = gpd.read_file(ap_gpkg, layer="agri_nearby_pools")

    res_ap = [lookup(r["codmun"], r["reference"]) for _, r in flagged.iterrows()]
    flagged["construction_year"] = pd.array([x[0] for x in res_ap], dtype="Int64")
    flagged["official_area_m2"] = [x[1] for x in res_ap]
    flagged["era_band"] = [x[2] for x in res_ap]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / ap_gpkg.name
        flagged.to_file(tmp, layer="agri_with_pool_25m", driver="GPKG")
        pools.to_file(tmp, layer="agri_nearby_pools", driver="GPKG")
        shutil.copy2(tmp, ap_gpkg)
    print(f"AgriPool agri_with_pool_25m: {int(flagged['construction_year'].notna().sum())}/{len(flagged)} with year")
    print("  AgriPool era_band:", flagged["era_band"].value_counts().to_dict())
    enp_ap = flagged[flagged["enp_name"].fillna("") != ""]
    print("  ENP AgriPool suspects (5):")
    for _, r in enp_ap.iterrows():
        print(f"    {r['reference']} | {r['enp_name']} | built={r['construction_year']} ({r['era_band']}) | pool={r['max_pool_m2']} m2")

    write_agripool_report(1579, flagged, pools, 116.3, cdir / "SouthTenerife_Coast_AgriPool_Report.md")
    print("Regenerated SouthTenerife_Coast_AgriPool_Report.md")

    # 3. Stage 3 ENP VLM GPKG (join parent Catastro building age by parcel_rc)
    s3_gpkg = cdir / "SouthTenerife_Coast_Stage3_VLM.gpkg"
    s3 = gpd.read_file(s3_gpkg, layer="vlm_gemini_enp_p90")
    res_s3 = [
        lookup(r["codmun"], r.get("parcel_rc") or "") if str(r.get("parcel_rc") or "").strip() not in ("", "-") else (None, None, "unknown")
        for _, r in s3.iterrows()
    ]
    s3["parent_construction_year"] = pd.array([x[0] for x in res_s3], dtype="Int64")
    s3["parent_era_band"] = [x[2] for x in res_s3]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / s3_gpkg.name
        s3.to_file(tmp, layer="vlm_gemini_enp_p90", driver="GPKG")
        shutil.copy2(tmp, s3_gpkg)
    print(f"Stage 3 ENP parent_construction_year: {int(s3['parent_construction_year'].notna().sum())}/{len(s3)} matched")
    print("  Stage 3 parent_era_band:", s3["parent_era_band"].value_counts().to_dict())
    print(f"Backfill finished in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
