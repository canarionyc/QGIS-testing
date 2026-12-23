"""Generate crisp vector SVG figures for Informe_Final (no PNG copies; SVG always wins).

Produces under final_report/figures/:
  1. fig_workflow_dual.svg         (Graphviz dot -Tsvg dual Direct + Reverse flowchart)
  2. fig_enp_funnel_cee.svg        (Visual QC funnel 63->7 + Official CEE 0/8 vs 3/3)
  3. fig_municipality_sr_bars.svg  (12-municipality coastal corridor scoreboard from PostGIS)
  4. fig_novv_srxx_chart.svg       (45 non-VV Extrahoteleros/Hoteleros on Suelo Rustico by SRXX)
  5. fig_risk_breakdown.svg        (Worked 0-100 Risk Score stacked component bars)
  6. fig_legal_timeline.svg        (1994-2026 Canary Islands legal & technical timeline)
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG_DIR = Path(__file__).resolve().parent / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean print styling for all matplotlib SVGs (preserve editable text, crisp typography)
plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Calibri", "Arial", "DejaVu Sans"],
        "svg.fonttype": "none",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "text.color": "#1E293B",
        "axes.labelcolor": "#334155",
        "xtick.color": "#475569",
        "ytick.color": "#334155",
    }
)


def build_graphviz_workflow() -> None:
    dot_src = r"""
digraph DualPipeline {
    graph [rankdir=TB, fontname="Calibri", fontsize=11, bgcolor="white", pad="0.22", nodesep="0.32", ranksep="0.40", splines=ortho];
    node  [shape=box, style="rounded,filled", fontname="Calibri", fontsize=10, margin="0.14,0.08", penwidth=1.3];
    edge  [fontname="Calibri", fontsize=8.8, color="#475569", arrowsize=0.75, penwidth=1.2];

    subgraph cluster_base {
        label="Base Territorial Oficial (EPSG:4083 · 12 Municipios Costeros + 18 EENNPP)";
        style="rounded,filled"; color="#94A3B8"; fillcolor="#F8FAFC"; fontsize=10.5; fontcolor="#1B365D";
        B1 [label="Ortofoto GRAFCAN\n12,5 cm/px (VRT)", fillcolor="#E0F2FE", color="#0284C7"];
        B2 [label="Planeamiento SIPU\nCLA.shp (SR*) + EENNPP", fillcolor="#E0F2FE", color="#0284C7"];
        B3 [label="Catastro INSPIRE\nParcelas + Edificios + OVC", fillcolor="#E0F2FE", color="#0284C7"];
    }

    subgraph cluster_direct {
        label="FLUJO DIRECTO (Territorio -> Anomalías Físicas)";
        style="rounded,filled"; color="#2563EB"; fillcolor="#EFF6FF"; fontsize=10.5; fontcolor="#1E3A8A";
        D0  [label="Fase 0 · Cruce CLA × Catastro\n4.678 edificios SR* (1.579 agrarios)", fillcolor="#FFFFFF", color="#2563EB"];
        D0b [label="Fase 0b · Escáner HSV Piscinas\n420 agrarios con piscina (5 en ENP)", fillcolor="#FFFFFF", color="#2563EB"];
        D2  [label="Fase 2 · IA DINOv2 + SAM 2.1\n2.535 obras sin catastrar (44 en ENP)", fillcolor="#FFFFFF", color="#2563EB"];
        D3  [label="Fase 3 · VLM Gemini (44 ENP)\n8 viviendas · 17 almacenes · 19 FP", fillcolor="#DBEAFE", color="#1D4ED8"];
        D0 -> D0b;
        D0 -> D2 -> D3;
    }

    subgraph cluster_reverse {
        label="FLUJO INVERSO (Turismo -> Territorio + CEE)";
        style="rounded,filled"; color="#D97706"; fillcolor="#FFFBEB"; fontsize=10.5; fontcolor="#92400E";
        R1 [label="Paso 1 · Rejilla 18 EENNPP\n96 círculos (200 m) sobre fincas", fillcolor="#FFFFFF", color="#D97706"];
        R2 [label="Paso 2 · Mercado Dual\n30.416 VV + 662 no-VV + Places API", fillcolor="#FFFFFF", color="#D97706"];
        R3 [label="Paso 3 · Enlace Exacto + CEE\nCLA + Catastro OVC + 402k RCEE", fillcolor="#FFFFFF", color="#D97706"];
        R4 [label="Paso 4 · QC Visual (Street View)\n63 -> 7 reales (56 descartados)", fillcolor="#FEF3C7", color="#B45309"];
        R1 -> R2 -> R3 -> R4;
    }

    subgraph cluster_out {
        label="CONVERGENCIA Y ENTREGABLES OPERATIVOS";
        style="rounded,filled"; color="#0F766E"; fillcolor="#F0FDFA"; fontsize=10.5; fontcolor="#134E4A";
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
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.6), gridspec_kw={"width_ratios": [1.25, 1.0]})
    fig.patch.set_facecolor("white")

    # Left: Visual QC Funnel (63 raw entities across 18 ENPs)
    cats = ["Solape urbano\n(SUC / SUSNO)", "Marcador erróneo\n(pines / laderas)", "Casos reales\nverificados ENP/SR"]
    vals = [33, 23, 7]
    colors = ["#94A3B8", "#CBD5E1", "#DC2626"]
    y = np.arange(len(cats))
    bars = ax1.barh(y, vals, color=colors, height=0.55, edgecolor="#334155", linewidth=0.7)
    ax1.set_yticks(y)
    ax1.set_yticklabels(cats, fontsize=9.5, fontweight="bold")
    ax1.set_xlim(0, 41)
    ax1.set_xlabel("Entidades analizadas (total = 63 en 7 ENP; 11 ENP limpios)", fontsize=8.8)
    ax1.set_title("A. Depuración visual en 18 EENNPP (Flujo Inverso)", fontsize=10.5, fontweight="bold", color="#1B365D", pad=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for b, v in zip(bars, vals):
        pct = v / 63.0 * 100.0
        ax1.text(v + 0.8, b.get_y() + b.get_height() / 2, f"{v} ({pct:.1f}%)", va="center", fontsize=9.2, fontweight="bold")

    # Right: Official Canarias CEE separation (8 flagged vs 3 compliant parcels)
    groups = ["Casos con alerta\n(Directo + Inverso)", "Parcelas conformes\n/ registradas"]
    has_cee = [0, 3]
    no_cee = [8, 0]
    x = np.arange(len(groups))
    ax2.bar(x, no_cee, width=0.48, color="#DC2626", label="Sin CEE oficial (0)", edgecolor="#7F1D1D", linewidth=0.7)
    ax2.bar(x, has_cee, bottom=no_cee, width=0.48, color="#0F766E", label="Con CEE vigente (D / E / G)", edgecolor="#134E4A", linewidth=0.7)
    ax2.set_xticks(x)
    ax2.set_xticklabels(groups, fontsize=9.2, fontweight="bold")
    ax2.set_ylim(0, 10.2)
    ax2.set_ylabel("Número de fincas verificadas", fontsize=8.8)
    ax2.set_title("B. Cruce Registro Oficial CEE (402.363 exp.)", fontsize=10.5, fontweight="bold", color="#1B365D", pad=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.text(0, 8.3, "8 / 8 (100%)\nSIN CEE", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#B91C1C")
    ax2.text(1, 3.3, "3 / 3 (100%)\nCON CEE", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#0F766E")
    ax2.legend(loc="upper right", frameon=True, fontsize=8.2)

    fig.tight_layout(pad=1.2)
    out = FIG_DIR / "fig_enp_funnel_cee.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_municipality_scoreboard() -> None:
    # Query live v_municipality_scoreboard from PostGIS via psql CSV
    cmd = [
        r"C:\OSGeo4W\bin\psql.exe",
        "-h", "localhost", "-p", "5432", "-U", "postgres", "-d", "urban_aerial_police",
        "-t", "-A", "-F", ",",
        "-c", "SELECT municipio, agri_with_pool_25m, s2_pending_vlm FROM tenerife_coast.v_municipality_scoreboard ORDER BY s2_pending_vlm DESC;",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    munis, pools, s2 = [], [], []
    for line in res.stdout.strip().splitlines():
        if not line.strip():
            continue
        m, p, c = line.split(",")
        munis.append(m.strip())
        pools.append(int(p))
        s2.append(int(c))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.1), sharey=True)
    fig.patch.set_facecolor("white")
    y = np.arange(len(munis))[::-1]

    b1 = ax1.barh(y, s2, color="#1B365D", height=0.62)
    ax1.set_yticks(y)
    ax1.set_yticklabels(munis, fontsize=8.8, fontweight="bold")
    ax1.set_xlabel("Candidatos Fase 2 sin catastrar (pend. VLM)", fontsize=8.6)
    ax1.set_title("A. Obra no catastrada (total = 2.417)", fontsize=10, fontweight="bold", color="#1B365D")
    ax1.set_xlim(0, max(s2) * 1.18)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, val in zip(b1, s2):
        ax1.text(val + 12, bar.get_y() + bar.get_height() / 2, str(val), va="center", fontsize=8.2, fontweight="bold")

    b2 = ax2.barh(y, pools, color="#0284C7", height=0.62)
    ax2.set_xlabel("Edificios agrarios con piscina <= 25 m", fontsize=8.6)
    ax2.set_title("B. Sospechosos agrario + piscina (total = 420)", fontsize=10, fontweight="bold", color="#0369A1")
    ax2.set_xlim(0, max(pools) * 1.18)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, val in zip(b2, pools):
        ax2.text(val + 2, bar.get_y() + bar.get_height() / 2, str(val), va="center", fontsize=8.2, fontweight="bold")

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

    fig, ax = plt.subplots(figsize=(8.8, 3.3))
    fig.patch.set_facecolor("white")
    x = np.arange(len(sr_labels))
    w = 0.56
    ax.bar(x, casas_r, w, label="Casa Rural (37)", color="#0F766E")
    ax.bar(x, hoteles_r, w, bottom=casas_r, label="Hotel Rural (5)", color="#D97706")
    ax.bar(x, otros, w, bottom=casas_r + hoteles_r, label="Pensión / Viv. Turística (3)", color="#6366F1")

    totals = casas_r + hoteles_r + otros
    for xi, tot in zip(x, totals):
        ax.text(xi, tot + 0.5, str(int(tot)), ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#1E293B")

    ax.set_xticks(x)
    ax.set_xticklabels(sr_labels, fontsize=8.6, fontweight="bold")
    ax.set_ylabel("Establecimientos en Suelo Rústico", fontsize=8.8)
    ax.set_ylim(0, 29)
    ax.set_title("Alojamientos Reglados no-VV en Suelo Rústico por Categoría SRXX (total = 45)", fontsize=10.5, fontweight="bold", color="#1B365D", pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper right", frameon=True, fontsize=8.6)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig_novv_srxx_chart.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_risk_breakdown_chart() -> None:
    cases = [
        "Casa Martin (Guaza)",
        "Tenplata (Erques)",
        "Jardines de Ifonche",
        "Pin erróneo (C. del Rey)",
        "Solape urbano (Palm-Mar)",
    ][::-1]
    # Components: ENP/Buf, Shadow VV, Agri Disguise, Post-1994, Unfinished, QC Demotion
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
        ax.text(tot + 1.5, yi, f"{int(tot)} pts", va="center", fontsize=9.0, fontweight="bold", color="#0F172A")

    ax.set_yticks(y)
    ax.set_yticklabels(cases, fontsize=9.0, fontweight="bold")
    ax.set_xlim(0, 105)
    ax.set_xlabel("Puntuación de riesgo determinista (0–100)", fontsize=8.8)
    ax.set_title("Desglose aditivo del Índice de Riesgo en 5 casos tipo", fontsize=10.5, fontweight="bold", color="#1B365D", pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right", ncol=2, fontsize=7.8, frameon=True)

    fig.tight_layout(pad=1.0)
    out = FIG_DIR / "fig_risk_breakdown.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def build_legal_timeline() -> None:
    milestones = [
        (1994, "Ley 12/1994\nRed EENNPP &\nPGO Arona", "#1B365D", 1),
        (2006, "Decreto 117/2006\nHabitabilidad\n(>= 25 m²)", "#0F766E", -1),
        (2014, "TSJC 2014\nAnulación PGO\nArona 2011", "#64748B", 1),
        (2015, "Decreto 113/2015\nReglamento VV\nCanarias", "#D97706", -1),
        (2017, "Ley 4/2017\nLey del Suelo\nde Canarias", "#2563EB", 1),
        (2021, "RD 390/2021\nCEE obligatorio\nen alquiler", "#DC2626", -1),
        (2026, "Auditoría 2026\nDoble Flujo\n18 EENNPP", "#0F766E", 1),
    ]
    fig, ax = plt.subplots(figsize=(9.0, 2.55))
    fig.patch.set_facecolor("white")
    xs = np.linspace(0.5, 9.5, len(milestones))
    ax.plot([0.2, 9.8], [0, 0], color="#334155", linewidth=2.2, zorder=1)

    for x, (yr, txt, col, side) in zip(xs, milestones):
        ax.scatter([x], [0], s=85, color=col, edgecolor="white", linewidth=1.5, zorder=3)
        y_off = 0.52 * side
        ax.plot([x, x], [0, y_off * 0.72], color=col, linewidth=1.2, linestyle="-", zorder=2)
        va = "bottom" if side > 0 else "top"
        ax.text(
            x, y_off * 0.78, txt, ha="center", va=va, fontsize=8.0, fontweight="bold",
            color="#1E293B", bbox=dict(boxstyle="round,pad=0.28", facecolor="#F8FAFC", edgecolor=col, linewidth=1.0),
        )
        ax.text(x, -0.17 * side, str(yr), ha="center", va="center", fontsize=8.3, fontweight="bold", color=col)

    ax.set_xlim(0, 10)
    ax.set_ylim(-1.18, 1.18)
    ax.axis("off")
    ax.set_title("Hitos normativos y técnicos de referencia (1994–2026)", fontsize=10.5, fontweight="bold", color="#1B365D", pad=4)

    fig.tight_layout(pad=0.6)
    out = FIG_DIR / "fig_legal_timeline.svg"
    fig.savefig(out, format="svg")
    fig.savefig(out.with_suffix(".pdf"), format="pdf")
    plt.close(fig)
    print(f"OK {out.name} + .pdf")


def main() -> int:
    build_graphviz_workflow()
    build_enp_funnel_and_cee()
    build_municipality_scoreboard()
    build_novv_srxx_chart()
    build_risk_breakdown_chart()
    build_legal_timeline()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
