"""Generate crisp vector SVG (+ companion PDF for XeLaTeX) figures for Informe_Final.

Produces under final_report/figures/:
  1. fig_viirs_trend_es.svg        (Spanish vector NOAA VIIRS 2015-2025 radiance index trend)
  2. fig_corridor_overview_map.svg (12-municipality coastal corridor + 18 EENNPP + 10 cases GIS map)
  3. fig_workflow_dual.svg         (Graphviz dual Direct + Reverse architecture flowchart)
  4. fig_enp_funnel_cee.svg        (Visual QC funnel 63->7 + Official CEE 0/8 vs 3/3)
  5. fig_municipality_sr_bars.svg  (12-municipality coastal corridor scoreboard from local GPKGs)
  6. fig_novv_srxx_chart.svg       (45 non-VV Extrahoteleros/Hoteleros on Suelo Rustico by SRXX)
  7. fig_risk_breakdown.svg        (Worked 0-100 Risk Score stacked component bars)
  8. fig_legal_timeline.svg        (1994-2026 Canary Islands legal & technical timeline)
"""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import subprocess

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

REPORT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = REPORT_DIR.parent
COASTAL_DIR = PROJECT_DIR / "coastal_corridor"
FIG_DIR = REPORT_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

VIIRS_JSON = Path(r"C:\dev\QGIS-testing\gee-testing\viirs_nightlights\viirs_timeseries_2015_2025.json")
MUN_SHP = Path(r"C:\dev\QGIS-testing\data\gobcan_unidades-administrativas_municipios\municipios.shp")
ENP_SHP = Path(r"C:\dev\QGIS-testing\data\eennpp\eennpp.shp")

# Clean print styling for all matplotlib SVGs/PDFs (TrueType embedding avoids dropped en-dashes in XeLaTeX)
plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "text.color": "#1E293B",
        "axes.labelcolor": "#334155",
        "xtick.color": "#475569",
        "ytick.color": "#334155",
    }
)

MUNI_ACCENTS = {
    "Guimar": "Güímar",
    "Guia de Isora": "Guía de Isora",
}


def build_viirs_trend_es() -> None:
    """Spanish publication-style vector trend chart from NOAA VIIRS 2015-2025 JSON."""
    ts_data = json.loads(VIIRS_JSON.read_text(encoding="utf-8"))
    years = list(range(2015, 2026))

    def idx100(key: str) -> np.ndarray:
        vals = np.array([ts_data[key][str(y)] for y in years], dtype=float)
        return 100.0 * vals / vals[0]

    fig, ax = plt.subplots(figsize=(8.8, 3.8))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#FAFCFF")

    series = [
        ("Granadilla_SanIsidro", "Granadilla / San Isidro / Puerto", "#BE123C", 2.5, "o", "-"),
        ("South_Tenerife", "Total Sur de Tenerife", "#1B365D", 2.8, "D", "-"),
        ("Adeje_Costa", "Costa Adeje / El Madroñal", "#D97706", 2.1, "^", "-"),
        ("Arona_Chafiras", "Arona / Las Chafiras / Los Cristianos", "#0F766E", 2.1, "s", "-"),
        ("Metro_North", "Área Metropolitana Norte (SC–La Laguna)", "#0284C7", 2.1, "o", "--"),
    ]

    ax.axhline(100, color="#94A3B8", lw=1.0, ls=":", zorder=1)
    ax.axvspan(2019.7, 2021.3, color="#E2E8F0", alpha=0.55, zorder=0)
    ax.text(2020.5, 80.3, "Caída turística\nCOVID-19", color="#475569", fontsize=8.0, ha="center", va="bottom", style="italic")

    for key, lbl, col, lw, mk, ls in series:
        yvals = idx100(key)
        delta_pct = yvals[-1] - 100.0
        sign = "+" if delta_pct >= 0 else "−"
        pct_str = f"{sign}{abs(delta_pct):.1f} %".replace(".", ",")
        ax.plot(
            years,
            yvals,
            color=col,
            lw=lw,
            ls=ls,
            marker=mk,
            markersize=4.8,
            label=f"{lbl} ({pct_str})",
            zorder=3,
        )

    ax.set_ylim(78, 138)
    ax.set_xlim(2014.7, 2025.3)
    ax.set_xticks(years)
    ax.set_xticklabels([str(y) for y in years], fontsize=8.6)
    ax.set_ylabel("Índice de radiancia nocturna (2015 = 100)", fontsize=8.8)
    ax.set_title(
        "Evolución de la radiancia nocturna en Tenerife (NOAA VIIRS, 2015–2025)",
        fontsize=10.6,
        fontweight="bold",
        color="#1B365D",
        pad=10,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.0, ncol=1)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig_viirs_trend_es.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_corridor_overview_map() -> None:
    """Publication-grade GIS overview map of the 12 coastal municipalities, 18 EENNPP, and 10 cases."""
    mun = gpd.read_file(MUN_SHP)
    tf = mun[mun["isla"].str.upper() == "TENERIFE"].to_crs("EPSG:4083")
    cz = gpd.read_file(COASTAL_DIR / "SouthTenerife_Coast_Stage0_Audit.gpkg", layer="coastal_zones_2500m").to_crs("EPSG:4083")
    enp = gpd.read_file(ENP_SHP)
    enp_tf = enp[enp["codigo"].str.startswith("T-")].to_crs("EPSG:4083")

    corridor_codes = set(cz["codmun"].astype(str))
    tf_corridor_muni = tf[tf["codmun"].astype(str).isin(corridor_codes)]

    # Identify the 18 audited coastal ENPs (intersecting coastal_zones, excluding inland Corona Forestal T-11)
    enp_coast = gpd.sjoin(enp_tf, cz[["geometry"]], predicate="intersects").drop_duplicates(subset=["codigo"])
    enp_18 = enp_coast[enp_coast["codigo"] != "T-11"].copy()
    enp_other = enp_tf[~enp_tf["codigo"].isin(set(enp_18["codigo"]))].copy()

    # Exact 10 verified cases (lat/lon -> EPSG:4083)
    cases = [
        (1, "alert", 28.09876, -16.72394),   # Hacienda Lomo Cardón (Bco. Infierno)
        (2, "alert", 28.03114, -16.68606),   # Casa Martin (Mta. Guaza)
        (3, "alert", 28.16212, -16.77918),   # Tenplata (Bco. Erques)
        (4, "alert", 28.09666, -16.72431),   # Villa Diana (Bco. Infierno)
        (5, "alert", 28.03777, -16.69294),   # Ampliación Palm-Mar (Mta. Guaza)
        (6, "alert", 28.16040, -16.78159),   # Finca con piscina (Bco. Erques)
        (7, "alert", 28.03336, -16.55836),   # Camping Mta. Roja (Mta. Roja)
        (8, "alert", 28.13043, -16.69236),   # Jardines de Ifonche (Bco. Infierno)
        (9, "ok",    28.15707, -16.79328),   # G. Inmob. Elodiaz (Bco. Erques)
        (10, "ok",   28.16445, -16.76369),   # VV A-38-4-0009267 (Bco. Erques)
    ]
    pts_gdf = gpd.GeoDataFrame(
        {"cid": [c[0] for c in cases], "kind": [c[1] for c in cases]},
        geometry=gpd.points_from_xy([c[3] for c in cases], [c[2] for c in cases]),
        crs="EPSG:4326",
    ).to_crs("EPSG:4083")

    # El Fraile pilot anchor
    fraile_pt = gpd.GeoSeries(gpd.points_from_xy([-16.678], [28.015]), crs="EPSG:4326").to_crs("EPSG:4083").iloc[0]

    fig, ax = plt.subplots(figsize=(9.0, 5.6))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#EEF6FB")

    # Base island municipalities
    tf.plot(ax=ax, color="#F1F5F9", edgecolor="#CBD5E1", linewidth=0.55, zorder=1)
    tf_corridor_muni.plot(ax=ax, color="#E2E8F0", edgecolor="#94A3B8", linewidth=0.75, zorder=2)

    # Other ENPs (soft context) and 18 audited coastal ENPs
    enp_other.plot(ax=ax, color="#D1FAE5", edgecolor="#A7F3D0", linewidth=0.45, alpha=0.45, zorder=3)
    enp_18.plot(ax=ax, color="#10B981", edgecolor="#065F46", linewidth=0.85, alpha=0.62, zorder=5)

    # 2.5 km coastal corridor band
    cz.plot(ax=ax, color="#1D4ED8", edgecolor="#1E3A8A", linewidth=1.0, alpha=0.22, zorder=4)
    cz.boundary.plot(ax=ax, color="#1E3A8A", linewidth=0.85, zorder=6)

    # Plot case pins (alerts vs compliant)
    alerts = pts_gdf[pts_gdf["kind"] == "alert"]
    oks = pts_gdf[pts_gdf["kind"] == "ok"]
    alerts.plot(ax=ax, color="#DC2626", edgecolor="white", markersize=46, linewidth=0.9, zorder=8)
    oks.plot(ax=ax, color="#0F766E", edgecolor="white", markersize=46, linewidth=0.9, zorder=8)
    ax.scatter([fraile_pt.x], [fraile_pt.y], marker="^", s=42, color="#D97706", edgecolor="white", linewidth=0.8, zorder=8)

    # Set tight geographic view covering the whole South & West Tenerife corridor + island context
    minx, miny, maxx, maxy = tf.total_bounds
    ax.set_xlim(minx - 15500, maxx + 5500)
    ax.set_ylim(miny - 8200, maxy - 10200)
    ax.set_aspect("equal")

    # Clean non-overlapping callouts placed in the ocean margins
    def add_callout(text: str, xy: tuple[float, float], xytext: tuple[float, float], edge: str, ha: str = "center") -> None:
        ax.annotate(
            text,
            xy=xy,
            xytext=xytext,
            fontsize=7.6,
            fontweight="bold",
            color="#0F172A",
            ha=ha,
            va="center",
            bbox=dict(boxstyle="round,pad=0.30", facecolor="white", edgecolor=edge, linewidth=1.1, alpha=0.96),
            arrowprops=dict(arrowstyle="-|>", color=edge, lw=1.0, shrinkA=2, shrinkB=4),
            zorder=10,
        )

    p_erques = pts_gdf[pts_gdf["cid"] == 3].geometry.iloc[0]
    p_infierno = pts_gdf[pts_gdf["cid"] == 1].geometry.iloc[0]
    p_ifonche = pts_gdf[pts_gdf["cid"] == 8].geometry.iloc[0]
    p_guaza = pts_gdf[pts_gdf["cid"] == 2].geometry.iloc[0]
    p_roja = pts_gdf[pts_gdf["cid"] == 7].geometry.iloc[0]

    add_callout(
        "Barranco de Erques\nAlertas: 38001A01100082 (Tenplata)\n  38001A01100074 (Finca)\nCEE: 002000400CS21E · 38001A01100444",
        (p_erques.x, p_erques.y),
        (p_erques.x - 19500, p_erques.y + 4800),
        "#DC2626",
        ha="left",
    )
    add_callout(
        "Barranco del Infierno\n38001A00400128 (Hacienda Lomo Cardón)\n38001A00400123 (Villa Diana)\n002400200CS31C (Jardines de Ifonche)",
        (p_infierno.x, p_infierno.y),
        (p_infierno.x - 23000, p_infierno.y - 2500),
        "#DC2626",
        ha="left",
    )
    # Secondary subtle pointer to 002400200CS31C (Jardines de Ifonche)
    ax.annotate(
        "",
        xy=(p_ifonche.x, p_ifonche.y),
        xytext=(p_infierno.x - 4200, p_infierno.y - 1200),
        arrowprops=dict(arrowstyle="-", color="#DC2626", lw=0.7, ls="--"),
        zorder=9,
    )
    add_callout(
        "Montaña de Guaza\n38006A00200020 (Casa Martin)\n38006A00200016 (Ampliación 358 m²)",
        (p_guaza.x, p_guaza.y),
        (p_guaza.x - 3600, p_guaza.y - 4500),
        "#DC2626",
        ha="right",
    )
    add_callout(
        "Piloto El Fraile\n(Arona · 191 tarjetas VLM)",
        (fraile_pt.x, fraile_pt.y),
        (fraile_pt.x + 1200, fraile_pt.y - 5600),
        "#D97706",
        ha="left",
    )
    add_callout(
        "Montaña Roja\n38017A00200083 (Camping Mta. Roja)",
        (p_roja.x, p_roja.y),
        (p_roja.x + 11500, p_roja.y - 3200),
        "#DC2626",
        ha="left",
    )

    # Subtle coastal corridor endpoints labels (Radazul / El Rosario & Los Gigantes / Santiago del Teide)
    rosario_geom = cz[cz["codmun"].astype(str) == "38032"].geometry.iloc[0].centroid
    st_geom = cz[cz["codmun"].astype(str) == "38040"].geometry.iloc[0].centroid
    guimar_geom = cz[cz["codmun"].astype(str) == "38020"].geometry.iloc[0].centroid
    arico_geom = cz[cz["codmun"].astype(str) == "38005"].geometry.iloc[0].centroid

    for lbl, pt, dx, dy in [
        ("El Rosario\n(Radazul)", rosario_geom, 5800, -1500),
        ("Güímar /\nCandelaria", guimar_geom, 7200, -2500),
        ("Arico /\nFasnia", arico_geom, 6500, -2200),
        ("Santiago del Teide\n(Los Gigantes)", st_geom, -9500, 3200),
    ]:
        ax.annotate(
            lbl,
            xy=(pt.x, pt.y),
            xytext=(pt.x + dx, pt.y + dy),
            fontsize=7.0,
            color="#334155",
            ha="center",
            va="center",
            arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.6),
            zorder=7,
        )

    # Scale bar (10 km) in bottom right
    sb_x = maxx - 12500
    sb_y = miny - 5200
    ax.plot([sb_x, sb_x + 10000], [sb_y, sb_y], color="#0F172A", lw=2.4, zorder=10)
    ax.plot([sb_x, sb_x], [sb_y - 450, sb_y + 450], color="#0F172A", lw=1.4, zorder=10)
    ax.plot([sb_x + 5000, sb_x + 5000], [sb_y - 300, sb_y + 300], color="#0F172A", lw=1.1, zorder=10)
    ax.plot([sb_x + 10000, sb_x + 10000], [sb_y - 450, sb_y + 450], color="#0F172A", lw=1.4, zorder=10)
    ax.text(sb_x, sb_y + 900, "0", fontsize=7.2, ha="center", color="#0F172A")
    ax.text(sb_x + 5000, sb_y + 900, "5", fontsize=7.2, ha="center", color="#0F172A")
    ax.text(sb_x + 10000, sb_y + 900, "10 km", fontsize=7.2, ha="center", fontweight="bold", color="#0F172A")

    # North arrow top right
    nx, ny = maxx - 1500, maxy - 14500
    ax.annotate("N", xy=(nx, ny + 3200), xytext=(nx, ny), ha="center", va="center",
                fontsize=9.5, fontweight="bold", color="#1B365D",
                arrowprops=dict(arrowstyle="-|>", color="#1B365D", lw=1.6), zorder=10)

    # Legend in upper-left ocean corner
    handles = [
        Patch(facecolor="#1D4ED8", edgecolor="#1E3A8A", alpha=0.35, label="Corredor costero 2,5 km (12 municipios)"),
        Patch(facecolor="#10B981", edgecolor="#065F46", alpha=0.65, label="18 EENNPP costeros auditados"),
        Patch(facecolor="#D1FAE5", edgecolor="#A7F3D0", alpha=0.55, label="Resto de EENNPP insulares (contexto)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#DC2626", markeredgecolor="white", markersize=7.5, label="Casos ENP con alerta y sin CEE (8 fincas)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#0F766E", markeredgecolor="white", markersize=7.5, label="Casos conformes con CEE vigente (2 fincas)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D97706", markeredgecolor="white", markersize=7.5, label="Piloto diagnóstico (El Fraile, Arona)"),
    ]
    ax.legend(handles=handles, loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.3, framealpha=0.95)

    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#94A3B8")
        sp.set_linewidth(0.8)
    ax.set_title(
        "Ámbito territorial: Corredor Costero Sur y Oeste (12 municipios · 18 EENNPP · 10 casos verificados)",
        fontsize=10.2,
        fontweight="bold",
        color="#1B365D",
        pad=8,
    )

    fig.tight_layout(pad=0.6)
    out = FIG_DIR / "fig_corridor_overview_map.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_graphviz_workflow() -> None:
    dot_src = r"""
digraph DualPipeline {
    graph [rankdir=TB, fontname="DejaVu Sans", fontsize=10.5, bgcolor="white", pad="0.20", nodesep="0.30", ranksep="0.38", splines=ortho];
    node  [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=9.2, margin="0.14,0.08", penwidth=1.3];
    edge  [fontname="DejaVu Sans", fontsize=8.5, color="#475569", arrowsize=0.75, penwidth=1.2];

    subgraph cluster_base {
        label="Base Territorial Oficial (EPSG:4083 · 12 Municipios Costeros + 18 EENNPP)";
        style="rounded,filled"; color="#94A3B8"; fillcolor="#F8FAFC"; fontsize=10.0; fontcolor="#1B365D";
        B1 [label="Ortofoto GRAFCAN\n12,5 cm/px (VRT)", fillcolor="#E0F2FE", color="#0284C7"];
        B2 [label="Planeamiento SIPU\nCLA.shp (SR*) + EENNPP", fillcolor="#E0F2FE", color="#0284C7"];
        B3 [label="Catastro INSPIRE\nParcelas + Edificios + OVC", fillcolor="#E0F2FE", color="#0284C7"];
    }

    subgraph cluster_direct {
        label="FLUJO DIRECTO (Territorio → Anomalías Físicas)";
        style="rounded,filled"; color="#2563EB"; fillcolor="#EFF6FF"; fontsize=10.0; fontcolor="#1E3A8A";
        D0  [label="Fase 0 · Cruce CLA × Catastro\n4.678 edificios SR* (1.579 agrarios)", fillcolor="#FFFFFF", color="#2563EB"];
        D0b [label="Fase 0b · Escáner HSV Piscinas\n420 agrarios con piscina (5 en ENP)", fillcolor="#FFFFFF", color="#2563EB"];
        D2  [label="Fase 2 · IA DINOv2 + SAM 2.1\n2.535 obras (2.417 pend. VLM; 44 ENP)", fillcolor="#FFFFFF", color="#2563EB"];
        D3  [label="Fase 3 · VLM Gemini (44 ENP)\n8 viviendas · 17 almacenes · 19 FP", fillcolor="#DBEAFE", color="#1D4ED8"];
        D0 -> D0b;
        D0 -> D2 -> D3;
    }

    subgraph cluster_reverse {
        label="FLUJO INVERSO (Turismo → Territorio + CEE)";
        style="rounded,filled"; color="#D97706"; fillcolor="#FFFBEB"; fontsize=10.0; fontcolor="#92400E";
        R1 [label="Paso 1 · Rejilla 18 EENNPP\n96 círculos (200 m) sobre fincas", fillcolor="#FFFFFF", color="#D97706"];
        R2 [label="Paso 2 · Mercado Dual\n30.416 VV + 662 no-VV + Places API", fillcolor="#FFFFFF", color="#D97706"];
        R3 [label="Paso 3 · Enlace Exacto + CEE\nCLA + Catastro OVC + 402.363 RCEE", fillcolor="#FFFFFF", color="#D97706"];
        R4 [label="Paso 4 · QC Visual (Street View)\n63 → 7 reales (56 descartados)", fillcolor="#FEF3C7", color="#B45309"];
        R1 -> R2 -> R3 -> R4;
    }

    subgraph cluster_out {
        label="CONVERGENCIA Y ENTREGABLES OPERATIVOS";
        style="rounded,filled"; color="#0F766E"; fillcolor="#F0FDFA"; fontsize=10.0; fontcolor="#134E4A";
        O1 [label="PostgreSQL / PostGIS\n12 tablas · 4 vistas (v_master_enp_cases)", fillcolor="#CCFBF1", color="#0F766E"];
        O2 [label="Proyecto QGIS Desktop\nSouthTenerife_Coast.qgs (47 marcadores)", fillcolor="#CCFBF1", color="#0F766E"];
        O3 [label="Dosieres A4 + Portal Web\n10 casos ENP · 8/8 sin CEE oficial", fillcolor="#1B365D", fontcolor="#FFFFFF", color="#1B365D"];
    }

    B1 -> D0b; B1 -> D2;
    B2 -> D0;  B2 -> R1;
    B3 -> D0;  B3 -> R3;

    D0b -> O1;
    D3  -> O1;
    R4  -> O1;
    O1 -> O2;
    O1 -> O3;
}
"""
    dot_path = FIG_DIR / "fig_workflow_dual.dot"
    svg_path = FIG_DIR / "fig_workflow_dual.svg"
    pdf_path = FIG_DIR / "fig_workflow_dual.pdf"
    dot_path.write_text(dot_src.strip() + "\n", encoding="utf-8")
    for fmt, outp in (("svg", svg_path), ("pdf", pdf_path)):
        res = subprocess.run(["dot", f"-T{fmt}", str(dot_path), "-o", str(outp)], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Graphviz dot -T{fmt} failed: {res.stderr}")
    print(f"OK {svg_path.name} + {pdf_path.name}")


def build_enp_funnel_and_cee() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.65), gridspec_kw={"width_ratios": [1.28, 1.0]})
    fig.patch.set_facecolor("white")

    # Left: Visual QC Funnel (63 raw entities across 18 ENPs)
    cats = ["Solape urbano\n(SUC / SUSNO)", "Marcador erróneo\n(pines / laderas)", "Casos reales\nverificados ENP/SR"]
    vals = [33, 23, 7]
    colors = ["#94A3B8", "#CBD5E1", "#DC2626"]
    y = np.arange(len(cats))
    bars = ax1.barh(y, vals, color=colors, height=0.55, edgecolor="#334155", linewidth=0.7)
    ax1.set_yticks(y)
    ax1.set_yticklabels(cats, fontsize=9.0, fontweight="bold")
    ax1.set_xlim(0, 44)
    ax1.set_xlabel("Entidades analizadas (total = 63 en 7 ENP; 11 ENP limpios)", fontsize=8.4)
    ax1.set_title("A. Depuración visual en 18 EENNPP (Flujo Inverso)", fontsize=10.0, fontweight="bold", color="#1B365D", pad=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for b, v in zip(bars, vals):
        pct_es = f"{v / 63.0 * 100.0:.1f} %".replace(".", ",")
        ax1.text(v + 0.8, b.get_y() + b.get_height() / 2, f"{v} ({pct_es})", va="center", fontsize=8.8, fontweight="bold")

    # Right: Official Canarias CEE separation (8 flagged vs 3 registered parcels)
    groups = ["Casos con alerta\n(8 fincas, Dir.+Inv.)", "Fincas registradas*\n(3 parcelas con CEE)"]
    has_cee = [0, 3]
    no_cee = [8, 0]
    x = np.arange(len(groups))
    ax2.bar(x, no_cee, width=0.46, color="#DC2626", label="Sin CEE oficial (0)", edgecolor="#7F1D1D", linewidth=0.7)
    ax2.bar(x, has_cee, bottom=no_cee, width=0.46, color="#0F766E", label="Con CEE vigente (D / E / G)", edgecolor="#134E4A", linewidth=0.7)
    ax2.set_xticks(x)
    ax2.set_xticklabels(groups, fontsize=8.8, fontweight="bold")
    ax2.set_ylim(0, 10.6)
    ax2.set_ylabel("Número de fincas verificadas", fontsize=8.4)
    ax2.set_title("B. Cruce Registro Oficial CEE (402.363 exp.)", fontsize=10.0, fontweight="bold", color="#1B365D", pad=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.text(0, 8.3, "8 / 8 (100 %)\nSIN CEE", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#B91C1C")
    ax2.text(1, 3.3, "3 / 3 (100 %)\nCON CEE", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#0F766E")
    ax2.legend(loc="upper right", frameon=True, fontsize=7.8)

    fig.tight_layout(pad=1.1)
    out = FIG_DIR / "fig_enp_funnel_cee.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_municipality_scoreboard() -> None:
    """Read municipality scoreboard directly from local GeoPackages (works offline without PostgreSQL)."""
    con_s2 = sqlite3.connect(str(COASTAL_DIR / "SouthTenerife_Coast_Stage2_Candidates.gpkg"))
    s2_map = dict(con_s2.execute("SELECT municipio, count(*) FROM pending_vlm_queue GROUP BY municipio").fetchall())
    con_s2.close()

    con_ap = sqlite3.connect(str(COASTAL_DIR / "SouthTenerife_Coast_AgriPool_Audit.gpkg"))
    ap_map = dict(con_ap.execute("SELECT municipio, count(*) FROM agri_with_pool_25m GROUP BY municipio").fetchall())
    con_ap.close()

    rows = sorted(s2_map.items(), key=lambda kv: kv[1], reverse=True)
    munis = [MUNI_ACCENTS.get(m, m) for m, _ in rows]
    s2 = [c for _, c in rows]
    pools = [ap_map.get(m, 0) for m, _ in rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.0), sharey=True)
    fig.patch.set_facecolor("white")
    y = np.arange(len(munis))[::-1]

    b1 = ax1.barh(y, s2, color="#1B365D", height=0.62)
    ax1.set_yticks(y)
    ax1.set_yticklabels(munis, fontsize=8.6, fontweight="bold")
    ax1.set_xlabel("Candidatos Fase 2 en cola VLM (de 2.535 totales)", fontsize=8.3)
    ax1.set_title("A. Obra sin catastrar — cola VLM (total = 2.417)", fontsize=9.6, fontweight="bold", color="#1B365D")
    ax1.set_xlim(0, max(s2) * 1.18)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, val in zip(b1, s2):
        ax1.text(val + 10, bar.get_y() + bar.get_height() / 2, str(val), va="center", fontsize=8.1, fontweight="bold")

    b2 = ax2.barh(y, pools, color="#0284C7", height=0.62)
    ax2.set_xlabel("Edificios agrarios con piscina ≤ 25 m", fontsize=8.3)
    ax2.set_title("B. Sospechosos agrario + piscina (total = 420)", fontsize=9.6, fontweight="bold", color="#0369A1")
    ax2.set_xlim(0, max(pools) * 1.18)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, val in zip(b2, pools):
        ax2.text(val + 2, bar.get_y() + bar.get_height() / 2, str(val), va="center", fontsize=8.1, fontweight="bold")

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig_municipality_sr_bars.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_novv_srxx_chart() -> None:
    sr_labels = ["SRAR\n(Asent. Rural)", "SRPA\n(Prot. Agraria)", "SRPP\n(Paisajística)", "SRPN\n(Prot. Natural)", "SRPT\n(Territorial)", "SRPC\n(Costera)", "SRPI\n(Infraestr.)"]
    casas_r = np.array([23, 8, 3, 1, 1, 1, 0])
    hoteles_r = np.array([1, 3, 0, 1, 0, 0, 0])
    otros = np.array([1, 0, 0, 0, 1, 0, 1])

    fig, ax = plt.subplots(figsize=(8.8, 3.15))
    fig.patch.set_facecolor("white")
    x = np.arange(len(sr_labels))
    w = 0.56
    ax.bar(x, casas_r, w, label="Casa Rural (37)", color="#0F766E")
    ax.bar(x, hoteles_r, w, bottom=casas_r, label="Hotel Rural (5)", color="#D97706")
    ax.bar(x, otros, w, bottom=casas_r + hoteles_r, label="Pensión / Viv. Turística (3)", color="#6366F1")

    totals = casas_r + hoteles_r + otros
    for xi, tot in zip(x, totals):
        ax.text(xi, tot + 0.5, str(int(tot)), ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#1E293B")

    ax.set_xticks(x)
    ax.set_xticklabels(sr_labels, fontsize=8.4, fontweight="bold")
    ax.set_ylabel("Establecimientos en Suelo Rústico", fontsize=8.5)
    ax.set_ylim(0, 29)
    ax.set_title("Alojamientos Reglados no-VV en Suelo Rústico por Categoría SRXX (total = 45)", fontsize=10.0, fontweight="bold", color="#1B365D", pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", frameon=True, fontsize=8.3)

    fig.tight_layout(pad=0.9)
    out = FIG_DIR / "fig_novv_srxx_chart.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_risk_breakdown_chart() -> None:
    cases = [
        "38006A00200020 (Casa Martin)",
        "38001A01100082 (Tenplata)",
        "002400200CS31C (Ifonche)",
        "38001A00400461 (Pin erróneo)",
        "2813701CS3021S (Solape SUC)",
    ][::-1]
    enp = np.array([10, 25, 10, 0, 0])[::-1]
    shd = np.array([25, 0, 25, 0, 0])[::-1]
    agr = np.array([20, 20, 0, 0, 0])[::-1]
    p94 = np.array([20, 20, 0, 0, 0])[::-1]
    unf = np.array([15, 15, 0, 0, 0])[::-1]
    dem = np.array([0, 0, 0, 15, 10])[::-1]

    fig, ax = plt.subplots(figsize=(8.8, 3.2))
    fig.patch.set_facecolor("white")
    y = np.arange(len(cases))
    h = 0.54
    left = np.zeros(len(cases))
    series = [
        (enp, "ENP / Perímetro SR (+25/+10)", "#1B365D"),
        (shd, "Sin registro VV (+25)", "#DC2626"),
        (agr, "Disfraz agrario (+20)", "#D97706"),
        (p94, "Pos-1994 (+20)", "#7C3AED"),
        (unf, "Inacabado visual (+15)", "#EC4899"),
        (dem, "Descartado por QC visual (=15/=10)", "#94A3B8"),
    ]
    for vals, lbl, col in series:
        ax.barh(y, vals, left=left, height=h, color=col, label=lbl, edgecolor="white", linewidth=0.6)
        left += vals

    for yi, tot in zip(y, left):
        ax.text(tot + 1.5, yi, f"{int(tot)} pts", va="center", fontsize=8.8, fontweight="bold", color="#0F172A")

    ax.set_yticks(y)
    ax.set_yticklabels(cases, fontsize=8.8, fontweight="bold")
    ax.set_xlim(0, 105)
    ax.set_xlabel("Puntuación de riesgo determinista (0–100)", fontsize=8.6)
    ax.set_title("Desglose aditivo del Índice de Riesgo en 5 casos tipo", fontsize=10.2, fontweight="bold", color="#1B365D", pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", ncol=2, fontsize=7.6, frameon=True)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig_risk_breakdown.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_legal_timeline() -> None:
    milestones = [
        (1994, "Ley 12/1994\nRed EENNPP &\nPGO Arona", "#1B365D", 1),
        (2006, "Decreto 117/2006\nHabitabilidad\n(≥ 25 m²)", "#0F766E", -1),
        (2014, "TSJC 2014\nAnulación PGO\nArona 2011", "#64748B", 1),
        (2015, "Decreto 113/2015\nReglamento VV\nCanarias", "#D97706", -1),
        (2017, "Ley 4/2017\nLey del Suelo\nde Canarias", "#2563EB", 1),
        (2021, "RD 390/2021\nCEE obligatorio\nen alquiler", "#DC2626", -1),
        (2026, "Auditoría 2026\nDoble Flujo\n18 EENNPP", "#0F766E", 1),
    ]
    fig, ax = plt.subplots(figsize=(9.0, 2.35))
    fig.patch.set_facecolor("white")
    xs = np.linspace(0.5, 9.5, len(milestones))
    ax.plot([0.2, 9.8], [0, 0], color="#334155", linewidth=2.2, zorder=1)

    for x, (yr, txt, col, side) in zip(xs, milestones):
        ax.scatter([x], [0], s=80, color=col, edgecolor="white", linewidth=1.5, zorder=3)
        y_off = 0.52 * side
        ax.plot([x, x], [0, y_off * 0.72], color=col, linewidth=1.2, linestyle="-", zorder=2)
        va = "bottom" if side > 0 else "top"
        ax.text(
            x, y_off * 0.78, txt, ha="center", va=va, fontsize=7.8, fontweight="bold",
            color="#1E293B", bbox=dict(boxstyle="round,pad=0.26", facecolor="#F8FAFC", edgecolor=col, linewidth=1.0),
        )
        ax.text(x, -0.17 * side, str(yr), ha="center", va="center", fontsize=8.1, fontweight="bold", color=col)

    ax.set_xlim(0, 10)
    ax.set_ylim(-1.18, 1.18)
    ax.axis("off")
    ax.set_title("Hitos normativos y técnicos de referencia (1994–2026)", fontsize=10.2, fontweight="bold", color="#1B365D", pad=4)

    fig.tight_layout(pad=0.5)
    out = FIG_DIR / "fig_legal_timeline.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def main() -> int:
    build_viirs_trend_es()
    build_corridor_overview_map()
    build_graphviz_workflow()
    build_enp_funnel_and_cee()
    build_municipality_scoreboard()
    build_novv_srxx_chart()
    build_risk_breakdown_chart()
    build_legal_timeline()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
