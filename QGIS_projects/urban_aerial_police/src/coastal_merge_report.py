"""Merge all 12 coastal municipalities' Stage 2 candidates and generate master report."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List

import geopandas as gpd
import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge 12-municipality coastal corridor Stage 0 + Stage 2 outputs.")
    parser.add_argument("--corridor-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    args = parser.parse_args()

    cdir = Path(args.corridor_dir)
    s0_list = json.loads((cdir / "stage0_summary.json").read_text(encoding="utf-8"))

    rows: List[Dict] = []
    all_cands = []
    all_blobs = []

    for s0 in s0_list:
        code = s0["codmun"]
        slug = s0["slug"]
        om_p = cdir / f"{code}_{slug}_ortho_meta.json"
        s2_p = cdir / f"{code}_{slug}_stage2_meta.json"
        s2_gpkg = cdir / f"{code}_{slug}_stage2_candidates.gpkg"

        om = json.loads(om_p.read_text(encoding="utf-8")) if om_p.exists() else {}
        s2 = json.loads(s2_p.read_text(encoding="utf-8")) if s2_p.exists() else {}

        if s2_gpkg.exists():
            cg = gpd.read_file(s2_gpkg, layer="sam2_candidates_p90")
            if len(cg):
                all_cands.append(cg)
            try:
                bg = gpd.read_file(s2_gpkg, layer="dino_blobs_p90")
                if len(bg):
                    bg["codmun"] = code
                    bg["municipio"] = s0["municipio"]
                    all_blobs.append(bg)
            except Exception:
                pass

        rows.append({
            "codmun": code,
            "slug": slug,
            "municipio": s0["municipio"],
            "coastal_km2": s0["coastal_km2"],
            "sr_coastal_km2": s0["sr_coastal_km2"],
            "sr_buildings_s0": s0["sr_buildings"],
            "sr_residential_s0": s0["sr_residential"],
            "enp_buildings_s0": s0["enp_buildings"],
            "informal_parcelations_s0": s0["informal_parcelations"],
            "ortho_tiles_valid": om.get("tiles_valid", 0),
            "ortho_tiles_primary": om.get("primary", 0),
            "ortho_tiles_fallback": om.get("fallback", 0),
            "ortho_tiles_failed": om.get("failed", 0),
            "s2_candidates_total": s2.get("candidates_total", 0),
            "s2_pending_vlm": s2.get("pending_vlm", 0),
            "s2_overlaps_gt50": s2.get("overlaps_gt50", 0),
            "s2_hsv_pools": s2.get("hsv_pools", 0),
            "s2_enp_candidates": s2.get("enp_candidates", 0),
            "s2_near_pool_25m": s2.get("near_pool_25m", 0),
            "s2_cv_auc": (s2.get("probe_metrics") or {}).get("cv_auc", None),
        })

    master_s2 = cdir / "SouthTenerife_Coast_Stage2_Candidates.gpkg"
    if master_s2.exists():
        master_s2.unlink()

    if all_cands:
        merged_c = pd.concat(all_cands, ignore_index=True)
        merged_c.insert(0, "global_det_id", range(1, len(merged_c) + 1))
        merged_c.to_file(master_s2, layer="sam2_candidates_p90", driver="GPKG")
        pending_c = merged_c[merged_c["prefilter_tag"] == "pending_vlm"].copy()
        pending_c.to_file(master_s2, layer="pending_vlm_queue", driver="GPKG")
    else:
        merged_c = gpd.GeoDataFrame(columns=["global_det_id", "codmun", "municipio", "prefilter_tag", "geometry"], crs="EPSG:4083")
        merged_c.to_file(master_s2, layer="sam2_candidates_p90", driver="GPKG")

    if all_blobs:
        pd.concat(all_blobs, ignore_index=True).to_file(master_s2, layer="dino_blobs_p90", driver="GPKG")

    # Top hotspot parcels (pending_vlm) across entire corridor
    hotspots = []
    if len(merged_c):
        pend = merged_c[merged_c["prefilter_tag"] == "pending_vlm"]
        pend = pend[pend["parcel_rc"].fillna("") != ""]
        if len(pend):
            top = (
                pend.groupby(["municipio", "parcel_rc"])
                .agg(n=("global_det_id", "count"), area_m2=("area_m2", "sum"), zone=("ETIQUETA", "first"))
                .sort_values("n", ascending=False)
                .head(15)
                .reset_index()
            )
            hotspots = top.to_dict(orient="records")

    totals = {
        "coastal_km2": round(sum(r["coastal_km2"] for r in rows), 1),
        "sr_coastal_km2": round(sum(r["sr_coastal_km2"] for r in rows), 1),
        "sr_buildings_s0": sum(r["sr_buildings_s0"] for r in rows),
        "sr_residential_s0": sum(r["sr_residential_s0"] for r in rows),
        "enp_buildings_s0": sum(r["enp_buildings_s0"] for r in rows),
        "informal_parcelations_s0": sum(r["informal_parcelations_s0"] for r in rows),
        "ortho_tiles_valid": sum(r["ortho_tiles_valid"] for r in rows),
        "s2_candidates_total": sum(r["s2_candidates_total"] for r in rows),
        "s2_pending_vlm": sum(r["s2_pending_vlm"] for r in rows),
        "s2_overlaps_gt50": sum(r["s2_overlaps_gt50"] for r in rows),
        "s2_hsv_pools": sum(r["s2_hsv_pools"] for r in rows),
        "s2_enp_candidates": sum(r["s2_enp_candidates"] for r in rows),
        "s2_near_pool_25m": sum(r["s2_near_pool_25m"] for r in rows),
    }

    summary_obj = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "corridor": "Radazul (38032 El Rosario) -> Acantilado de Los Gigantes (38040 Santiago del Teide), 2.5 km coastal band",
        "totals": totals,
        "municipalities": rows,
        "top_unmapped_parcels_pending_vlm": hotspots,
    }
    (cdir / "SouthTenerife_Coast_Summary.json").write_text(
        json.dumps(summary_obj, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# South & West Tenerife Coastal Corridor — Overnight Audit Summary",
        "",
        f"Generated: `{summary_obj['generated_utc']}` · Band: **2.5 km inland from coastline** · Municipalities: **12** (`Radazul` -> `Acantilado de Los Gigantes`).",
        "Stage 3 visual classification is intentionally left queued (`pending_vlm_queue`) for tomorrow.",
        "",
        "## Totals Across All 12 Coastal Zones",
        f"- **Coastal area scanned:** `{totals['coastal_km2']} km²` (`Suelo Rústico SR*`: **`{totals['sr_coastal_km2']} km²`**)",
        f"- **Stage 0 (Catastro in SR*):** **`{totals['sr_buildings_s0']}`** buildings (**`{totals['sr_residential_s0']}`** `1_residential`, **`{totals['enp_buildings_s0']}`** inside Protected Natural Areas, **`{totals['informal_parcelations_s0']}`** informal parcelation *fincas* `>3,000 m²`)",
        f"- **Stage 1 (GRAFCAN Ortho Cache):** **`{totals['ortho_tiles_valid']}`** coastal tiles (`256×256 m @ 0.125 m/px`) cached & linked into cascading VRT",
        f"- **Stage 2 (Unmapped Candidates `strict_p90`):** **`{totals['s2_candidates_total']}`** total -> **`{totals['s2_pending_vlm']}`** queued for tomorrow's VLM (`{totals['s2_overlaps_gt50']}` auto-tagged `ampliacion_o_solape_catastro > 50 m²`, `{totals['s2_hsv_pools']}` auto-dropped HSV ghost pools, **`{totals['s2_enp_candidates']}`** inside ENP, **`{totals['s2_near_pool_25m']}`** with a pool/jacuzzi within 25 m)",
        "",
        "## Municipality-by-Municipality Scoreboard",
        "",
        "| Code | Municipality | Coast km² | SR km² | S0 SR Blds (Res) | S0 ENP | Inf. Parc | Tiles | S2 Total | Pending VLM | Ov>50m² | HSV Pool | S2 ENP |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['codmun']}` | {r['municipio']} | {r['coastal_km2']:.1f} | {r['sr_coastal_km2']:.1f} | "
            f"{r['sr_buildings_s0']} ({r['sr_residential_s0']}) | {r['enp_buildings_s0']} | {r['informal_parcelations_s0']} | "
            f"{r['ortho_tiles_valid']} | {r['s2_candidates_total']} | **{r['s2_pending_vlm']}** | "
            f"{r['s2_overlaps_gt50']} | {r['s2_hsv_pools']} | {r['s2_enp_candidates']} |"
        )
    lines.append(
        f"| **ALL** | **TOTAL (12)** | **{totals['coastal_km2']:.1f}** | **{totals['sr_coastal_km2']:.1f}** | "
        f"**{totals['sr_buildings_s0']} ({totals['sr_residential_s0']})** | **{totals['enp_buildings_s0']}** | "
        f"**{totals['informal_parcelations_s0']}** | **{totals['ortho_tiles_valid']}** | **{totals['s2_candidates_total']}** | "
        f"**{totals['s2_pending_vlm']}** | **{totals['s2_overlaps_gt50']}** | **{totals['s2_hsv_pools']}** | **{totals['s2_enp_candidates']}** |"
    )

    if hotspots:
        lines.extend([
            "",
            "## Top Unmapped Candidate Parcels (`pending_vlm` Queue)",
            "",
            "| Municipality | Parcel RC | Pending Candidates | Total Area (m²) | Zone |",
            "| :--- | :--- | ---: | ---: | :--- |",
        ])
        for h in hotspots:
            lines.append(f"| {h['municipio']} | `{h['parcel_rc']}` | {h['n']} | {h['area_m2']:.0f} | `{h['zone']}` |")

    lines.extend([
        "",
        "## Master Outputs Ready for QGIS & Tomorrow's Stage 3",
        "- `coastal_corridor/SouthTenerife_Coast_Stage0_Audit.gpkg` (`coastal_zones_2500m`, `cla_coastal_sr`, `sr_buildings_flagged`, `informal_parcelations`)",
        "- `coastal_corridor/SouthTenerife_Coast_Stage2_Candidates.gpkg` (`sam2_candidates_p90`, `pending_vlm_queue`, `dino_blobs_p90`)",
        "- `H:\\My Drive\\Programming & GIS\\GIS & Mapping\\data\\ortho_cache\\grafcan_cascading_cache.vrt` (all coastal tiles merged)",
    ])

    md_path = cdir / "SouthTenerife_Coast_Summary.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Merged Stage 2 master GPKG: {master_s2} ({len(merged_c)} candidates)")
    print(f"Summary report written: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
