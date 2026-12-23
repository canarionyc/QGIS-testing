"""Build standalone regional QGIS project for the South & West Tenerife Coastal Corridor.

Generates:
    coastal_corridor/SouthTenerife_Coast.qgs

Run via OSGeo4W PyQGIS launcher:
    C:\\OSGeo4W\\bin\\python-qgis-ltr.bat src\\build_coastal_qgis_project.py
"""

from __future__ import annotations

import os
import sys

# Ensure QGIS prefix path is configured for standalone execution
os.environ.setdefault("QGIS_PREFIX_PATH", "C:/OSGeo4W/apps/qgis-ltr")

from PyQt5.QtGui import QColor, QFont
from qgis.core import (
    QgsAction,
    QgsApplication,
    QgsBookmark,
    QgsCategorizedSymbolRenderer,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsFillSymbol,
    QgsMarkerSymbol,
    QgsPalLayerSettings,
    QgsProject,
    QgsRasterLayer,
    QgsRectangle,
    QgsReferencedRectangle,
    QgsRendererCategory,
    QgsRuleBasedRenderer,
    QgsTextBufferSettings,
    QgsTextFormat,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORRIDOR_DIR = os.path.join(BASE_DIR, "coastal_corridor")
OUT_QGS = os.path.join(CORRIDOR_DIR, "SouthTenerife_Coast.qgs")
STAGE0_GPKG = os.path.join(CORRIDOR_DIR, "SouthTenerife_Coast_Stage0_Audit.gpkg")
STAGE2_GPKG = os.path.join(CORRIDOR_DIR, "SouthTenerife_Coast_Stage2_Candidates.gpkg")
STAGE3_GPKG = os.path.join(CORRIDOR_DIR, "SouthTenerife_Coast_Stage3_VLM.gpkg")
AGRIPOOL_GPKG = os.path.join(CORRIDOR_DIR, "SouthTenerife_Coast_AgriPool_Audit.gpkg")
VV_GPKG = os.path.join(CORRIDOR_DIR, "Canarias_VV_Tenerife.gpkg")
NOVV_GPKG = os.path.join(CORRIDOR_DIR, "Canarias_Alojamientos_NoVV_Tenerife.gpkg")
ENP_VV_AUDIT_GPKG = os.path.join(CORRIDOR_DIR, "SouthTenerife_ENP_Vacation_Audit.gpkg")
ENP_SHP = r"H:\My Drive\Programming & GIS\GIS & Mapping\data\eennpp\eennpp.shp"
MASTER_VRT = r"H:\My Drive\Programming & GIS\GIS & Mapping\data\ortho_cache\grafcan_cascading_cache.vrt"


def make_fill_symbol(
    fill_rgba: str,
    outline_hex: str,
    outline_width: float = 0.6,
    fill_style: str = "solid",
    outline_style: str = "solid",
) -> QgsFillSymbol:
    return QgsFillSymbol.createSimple(
        {
            "color": fill_rgba,
            "style": fill_style,
            "outline_color": outline_hex,
            "outline_style": outline_style,
            "outline_width": str(outline_width),
            "outline_width_unit": "MM",
        }
    )


def apply_simple_labeling(
    layer: QgsVectorLayer,
    field_name: str,
    color_hex: str,
    font_size: float = 9.0,
    min_scale_denom: float | None = None,
) -> None:
    settings = QgsPalLayerSettings()
    settings.fieldName = field_name
    settings.isExpression = False
    settings.enabled = True

    tf = QgsTextFormat()
    font = QFont("Segoe UI", int(font_size))
    font.setBold(True)
    tf.setFont(font)
    tf.setSize(font_size)
    tf.setColor(QColor(color_hex))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.0)
    buf.setColor(QColor("#ffffff"))
    tf.setBuffer(buf)

    settings.setFormat(tf)
    if min_scale_denom is not None:
        settings.scaleVisibility = True
        settings.minimumScale = float(min_scale_denom)
        settings.maximumScale = 0.0

    layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
    layer.setLabelsEnabled(True)


def enable_map_tip(layer: QgsVectorLayer, html: str) -> None:
    layer.setMapTipTemplate(html)
    if hasattr(layer, "setMapTipsEnabled"):
        layer.setMapTipsEnabled(True)


def require_vector_layer(uri: str, name: str) -> QgsVectorLayer:
    layer = QgsVectorLayer(uri, name, "ogr")
    if not layer.isValid():
        raise RuntimeError(f"Invalid vector layer '{name}': {uri}")
    return layer


def add_vector_to_group(project: QgsProject, group, layer: QgsVectorLayer, visible: bool = True, show_count: bool = True):
    project.addMapLayer(layer, False)
    node = group.addLayer(layer)
    node.setItemVisibilityChecked(visible)
    if show_count:
        node.setCustomProperty("showFeatureCount", True)
    return node


def add_google_earth_3d_action(layer: QgsVectorLayer) -> None:
    act = QgsAction(
        QgsAction.OpenUrl,
        "Open in Google Earth 3D",
        "https://earth.google.com/web/@[% y(transform(centroid($geometry),'EPSG:4083','EPSG:4326')) %],[% x(transform(centroid($geometry),'EPSG:4083','EPSG:4326')) %],100a,220d,35y,0h,45t,0r",
        "",
        False,
        "GE 3D",
        {"Canvas", "Feature", "Field"},
    )
    layer.actions().addAction(act)


def build_stage3_enp_layer() -> QgsVectorLayer | None:
    if not os.path.exists(STAGE3_GPKG):
        return None
    uri = f"{STAGE3_GPKG}|layername=vlm_gemini_enp_p90"
    layer = QgsVectorLayer(uri, "Stage3_VLM_ENP_Gemini_v3", "ogr")
    if not layer.isValid():
        return None

    categories = [
        QgsRendererCategory(
            "vivienda",
            make_fill_symbol("239,68,68,76", "#ef4444", 0.8),
            "vivienda (dwelling)",
        ),
        QgsRendererCategory(
            "almacen_o_cobertizo",
            make_fill_symbol("245,158,11,76", "#f59e0b", 0.8),
            "almacen_o_cobertizo (shed/warehouse)",
        ),
        QgsRendererCategory(
            "ampliacion_o_solape_catastro",
            make_fill_symbol("139,92,246,64", "#8b5cf6", 0.7),
            "ampliacion_o_solape_catastro (overlap >50 m2)",
        ),
        QgsRendererCategory(
            "no_edificacion_fp",
            make_fill_symbol("148,163,184,30", "#94a3b8", 0.45),
            "no_edificacion_fp (filtered FP / pool)",
        ),
    ]
    layer.setRenderer(QgsCategorizedSymbolRenderer("vlm_class", categories))

    map_tip = (
        '<div style="width:380px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
        'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
        '<div style="background:#0f172a;color:#ffffff;padding:6px 8px;">'
        '<b>GID [% "global_det_id" %]</b> &nbsp; '
        '<span style="background:[% CASE '
        "WHEN \"vlm_class\" = 'vivienda' THEN '#ef4444' "
        "WHEN \"vlm_class\" = 'almacen_o_cobertizo' THEN '#f59e0b' "
        "WHEN \"vlm_class\" = 'ampliacion_o_solape_catastro' THEN '#8b5cf6' "
        "ELSE '#64748b' END %];color:#ffffff;padding:1px 6px;border-radius:3px;"
        'font-weight:bold;">[% "vlm_class" %]</span> &nbsp; '
        '[% round("vlm_confidence" * 100) %]% &nbsp;|&nbsp; '
        '[% round("area_m2", 1) %] m2 &nbsp;|&nbsp; '
        "[% coalesce(\"ETIQUETA\", 'SR') %]</div>"
        '<div style="background:#059669;color:#ffffff;padding:4px 8px;font-size:11px;">'
        '<b>[% "enp_name" %]</b> ([% "enp_cat" %]) | [% "municipio" %]</div>'
        '<div style="padding:7px 8px;line-height:1.35;">'
        '<div style="margin-bottom:4px;font-size:11px;color:#0f7669;"><b>Place / POI:</b> [% coalesce(nullif("place_context", \'\'), \'-\') %]</div>'
        '<div style="margin-bottom:5px;"><b>[% "reason_es" %]</b></div>'
        '<div style="margin-bottom:2px;"><span style="color:#475569;"><b>Roof:</b></span> [% "roof_obs" %]</div>'
        '<div style="margin-bottom:5px;"><span style="color:#475569;"><b>Context:</b></span> [% "context_obs" %]</div>'
        '<div style="font-size:10px;color:#475569;border-top:1px solid #e2e8f0;'
        'padding-top:4px;margin-bottom:5px;">'
        "RC: [% coalesce(\"parcel_rc\", '-') %] &nbsp;|&nbsp; "
        "Parent built: [% coalesce(\"parent_construction_year\", '-') %] ([% coalesce(\"parent_era_band\", '-') %])<br/>"
        "Pool 25m: [% CASE WHEN \"near_pool_25m_m2\" >= 2.5 THEN round(\"near_pool_25m_m2\", 1) || ' m2' ELSE 'no' END %] &nbsp;|&nbsp; "
        'Green roof: [% round(coalesce("green_roof_pct", 0), 0) %]% &nbsp;|&nbsp; '
        '[% "vlm_model" %]</div>'
        "<img src=\"file:///[% replace(\"card_path\", '\\\\', '/') %]\" width=\"364\" />"
        "</div></div>"
    )
    enable_map_tip(layer, map_tip)
    return layer


def build_cla_renderer(layer: QgsVectorLayer) -> QgsRuleBasedRenderer:
    root = QgsRuleBasedRenderer.Rule(None)

    groups = [
        (
            "3. Suelo Rústico - Ambiental y Territorial",
            [
                (
                    "SRPN / SRPE - Protección Natural y Especial",
                    "\"ETIQUETA\" LIKE 'SRPN%' OR \"ETIQUETA\" LIKE 'SRPE%'",
                    "#1b5e20",
                ),
                (
                    "SRPP - Protección Paisajística",
                    "\"ETIQUETA\" LIKE 'SRPP%'",
                    "#2e7d32",
                ),
                (
                    "SRPT - Protección Territorial",
                    "\"ETIQUETA\" LIKE 'SRPT%'",
                    "#81c784",
                ),
                (
                    "SRPC / SRPH - Cultural e Hidrológica",
                    "\"ETIQUETA\" = 'SRPC' OR \"ETIQUETA\" LIKE 'SRPH%'",
                    "#00897b",
                ),
            ],
        ),
        (
            "4. Suelo Rústico - Productivo",
            [
                (
                    "SRPA / SRPAG - Protección Agraria",
                    "\"ETIQUETA\" LIKE 'SRPA%'",
                    "#689f38",
                ),
                (
                    "SRPM - Protección Minera",
                    "\"ETIQUETA\" LIKE 'SRPM%'",
                    "#8d6e63",
                ),
            ],
        ),
        (
            "5. Suelo Rústico - Redes y Litoral",
            [
                (
                    "SRPL / SRPCO - Litoral y Costera",
                    "\"ETIQUETA\" LIKE 'SRPL%' OR \"ETIQUETA\" LIKE 'SRPCO%'",
                    "#0d47a1",
                ),
                (
                    "SRPI - Protección Infraestructuras",
                    "\"ETIQUETA\" LIKE 'SRPI%'",
                    "#546e7a",
                ),
            ],
        ),
        (
            "6. Suelo Rústico - Asentamiento y Común",
            [
                (
                    "SRAR / SRCR - Asentamiento Rural y Residual",
                    "\"ETIQUETA\" LIKE 'SRAR%' OR \"ETIQUETA\" LIKE 'SRCR%'",
                    "#fdd835",
                ),
            ],
        ),
    ]

    leaf_filters = []
    for group_label, rules in groups:
        g_rule = QgsRuleBasedRenderer.Rule(None, 0, 0, "", group_label)
        for label, expr, hex_color in rules:
            sym = make_fill_symbol(hex_color, "#263238", 0.15)
            child = QgsRuleBasedRenderer.Rule(sym, 0, 0, expr, label)
            g_rule.appendChild(child)
            leaf_filters.append((label, expr))
        root.appendChild(g_rule)

    else_sym = make_fill_symbol("#b0bec5", "#263238", 0.15)
    else_rule = QgsRuleBasedRenderer.Rule(else_sym, 0, 0, "ELSE", "Otros SR")
    else_rule.setIsElse(True)
    root.appendChild(else_rule)

    # Verify explicit rule coverage against all features in cla_coastal_sr
    ctx = QgsExpressionContext()
    ctx.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(layer))
    compiled = [QgsExpression(expr) for _, expr in leaf_filters]
    total = 0
    matched = 0
    unmatched_vals = set()
    for feat in layer.getFeatures():
        total += 1
        ctx.setFeature(feat)
        if any(bool(ex.evaluate(ctx)) for ex in compiled):
            matched += 1
        else:
            unmatched_vals.add(feat["ETIQUETA"])
    print(f"CLA matched: {matched}/{total} (unmatched={total - matched})")
    if unmatched_vals:
        print(f"  WARN unmatched ETIQUETA values: {sorted(str(v) for v in unmatched_vals)}")

    return QgsRuleBasedRenderer(root)


def main() -> int:
    os.makedirs(CORRIDOR_DIR, exist_ok=True)
    qgs = QgsApplication([], False)
    qgs.initQgis()
    try:
        project = QgsProject.instance()
        project.clear()
        crs_4083 = QgsCoordinateReferenceSystem("EPSG:4083")
        project.setCrs(crs_4083)
        project.setTitle("South & West Tenerife Coastal Corridor - Urban Aerial Police")
        root = project.layerTreeRoot()

        # 1. Stage 3 - VLM Verified (ENP) [optional until Stage 3 finishes]
        stage3_enp = build_stage3_enp_layer()
        has_stage3_enp = stage3_enp is not None
        if stage3_enp is not None:
            add_google_earth_3d_action(stage3_enp)
            g_s3 = root.addGroup("Stage 3 - VLM Verified (ENP)")
            add_vector_to_group(project, g_s3, stage3_enp, visible=True, show_count=True)
            print(f"Added Stage3_VLM_ENP_Gemini_v3 ({stage3_enp.featureCount()} features, valid={stage3_enp.isValid()})")

        # 1b. Stage 0b - Agricultural Pool Audit (2_agriculture + swimming pools)
        agri_pool_layer = None
        if os.path.exists(AGRIPOOL_GPKG):
            ap_blds = QgsVectorLayer(
                f"{AGRIPOOL_GPKG}|layername=agri_with_pool_25m",
                "Agri_Fraud_Suspects_With_Pool",
                "ogr",
            )
            ap_pools = QgsVectorLayer(
                f"{AGRIPOOL_GPKG}|layername=agri_nearby_pools",
                "Detected_Pools_Near_Agri",
                "ogr",
            )
            if ap_blds.isValid() and ap_pools.isValid():
                g_ap = root.addGroup("Stage 0b - Agricultural Pool Audit")
                ap_blds.setRenderer(
                    QgsCategorizedSymbolRenderer(
                        "pool_size_class",
                        [
                            QgsRendererCategory(
                                "swimming_pool",
                                make_fill_symbol("220,38,38,90", "#b91c1c", 0.85),
                                "2_agriculture + Swimming Pool (10-150 m2)",
                            ),
                            QgsRendererCategory(
                                "small_pool_or_jacuzzi",
                                make_fill_symbol("249,115,22,80", "#ea580c", 0.75),
                                "2_agriculture + Small Pool/Jacuzzi (2.5-10 m2)",
                            ),
                            QgsRendererCategory(
                                "large_water_basin",
                                make_fill_symbol("59,130,246,55", "#2563eb", 0.6),
                                "2_agriculture + Large Basin (>150 m2)",
                            ),
                        ],
                    )
                )
                enable_map_tip(
                    ap_blds,
                    '<div style="width:320px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
                    'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
                    '<div style="background:#b91c1c;color:#ffffff;padding:5px 8px;">'
                    '<b>[% "reference" %]</b> | 2_agriculture + Pool</div>'
                    '<div style="padding:6px 8px;line-height:1.4;">'
                    '[% "municipio" %] | Zone: [% coalesce("ETIQUETA", \'SR\') %]<br/>'
                    'ENP: [% coalesce(nullif("enp_name", \'\'), \'-\') %]<br/>'
                    'Bld: [% round("area_m2", 1) %] m2 | Built: [% coalesce("construction_year", \'-\') %] ([% coalesce("era_band", \'-\') %])<br/>'
                    'Max pool: <b>[% round("max_pool_m2", 1) %] m2</b> | '
                    'Pools in 25m: [% "pool_count_25m" %] | Nearest: [% round("min_pool_dist_m", 1) %] m'
                    "</div></div>",
                )
                add_google_earth_3d_action(ap_blds)
                add_vector_to_group(project, g_ap, ap_blds, visible=True, show_count=True)
                agri_pool_layer = ap_blds
                print(f"Added Agri_Fraud_Suspects_With_Pool ({ap_blds.featureCount()} features)")

                ap_pools.setRenderer(
                    QgsCategorizedSymbolRenderer(
                        "pool_size_class",
                        [
                            QgsRendererCategory(
                                "swimming_pool",
                                make_fill_symbol("6,182,212,95", "#0891b2", 0.7),
                                "Swimming Pool (10-150 m2)",
                            ),
                            QgsRendererCategory(
                                "small_pool_or_jacuzzi",
                                make_fill_symbol("34,211,238,95", "#06b6d4", 0.65),
                                "Small Pool / Jacuzzi (2.5-10 m2)",
                            ),
                            QgsRendererCategory(
                                "large_water_basin",
                                make_fill_symbol("59,130,246,75", "#1d4ed8", 0.65),
                                "Large Water Basin (>150 m2)",
                            ),
                        ],
                    )
                )
                add_vector_to_group(project, g_ap, ap_pools, visible=True, show_count=True)
                print(f"Added Detected_Pools_Near_Agri ({ap_pools.featureCount()} features)")

        # 2. Stage 2 - Unmapped AI Candidates
        g_s2 = root.addGroup("Stage 2 - Unmapped AI Candidates")

        s2_enp = require_vector_layer(
            f"{STAGE2_GPKG}|layername=pending_vlm_queue",
            "Stage2_ENP_Pending_VLM",
        )
        s2_enp.setSubsetString("\"enp_name\" <> '' AND \"enp_name\" IS NOT NULL")
        s2_enp.setRenderer(
            QgsCategorizedSymbolRenderer(
                "prefilter_tag",
                [
                    QgsRendererCategory(
                        "pending_vlm",
                        make_fill_symbol("255,0,255,55", "#ff00ff", 0.9),
                        "ENP Pending VLM",
                    )
                ],
            )
        )
        enable_map_tip(
            s2_enp,
            '<div style="width:320px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
            'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
            '<div style="background:#059669;color:#ffffff;padding:5px 8px;">'
            '<b>ENP Candidate GID [% "global_det_id" %]</b> | [% "municipio" %]</div>'
            '<div style="padding:6px 8px;line-height:1.4;">'
            '<b>[% "enp_name" %]</b> ([% "enp_cat" %])<br/>'
            'Area: [% round("area_m2", 1) %] m2 | Zone: [% coalesce("ETIQUETA", \'SR\') %]<br/>'
            'RC: [% coalesce("parcel_rc", \'-\') %]<br/>'
            "Pool 25m: [% CASE WHEN \"near_pool_25m_m2\" >= 2.5 THEN round(\"near_pool_25m_m2\", 1) || ' m2' ELSE 'no' END %] | "
            'Green roof: [% round(coalesce("green_roof_pct", 0), 0) %]%'
            "</div></div>",
        )
        add_google_earth_3d_action(s2_enp)
        add_vector_to_group(project, g_s2, s2_enp, visible=not has_stage3_enp, show_count=True)
        print(f"Added Stage2_ENP_Pending_VLM ({s2_enp.featureCount()} features, visible={not has_stage3_enp})")

        s2_pend = require_vector_layer(
            f"{STAGE2_GPKG}|layername=pending_vlm_queue",
            "Stage2_Pending_VLM_Queue",
        )
        s2_pend.renderer().setSymbol(make_fill_symbol("255,0,255,35", "#e11d48", 0.65))
        enable_map_tip(
            s2_pend,
            '<div style="width:320px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
            'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
            '<div style="background:#be123c;color:#ffffff;padding:5px 8px;">'
            '<b>GID [% "global_det_id" %]</b> | [% "municipio" %] | [% coalesce("ETIQUETA", \'SR\') %]</div>'
            '<div style="padding:6px 8px;line-height:1.4;">'
            'Area: [% round("area_m2", 1) %] m2 | DINO max: [% round("dino_prob_max", 3) %]<br/>'
            'ENP: [% coalesce(nullif("enp_name", \'\'), \'-\') %]<br/>'
            'RC: [% coalesce("parcel_rc", \'-\') %]<br/>'
            "Pool 25m: [% CASE WHEN \"near_pool_25m_m2\" >= 2.5 THEN round(\"near_pool_25m_m2\", 1) || ' m2' ELSE 'no' END %] | "
            'Green roof: [% round(coalesce("green_roof_pct", 0), 0) %]%'
            "</div></div>",
        )
        add_google_earth_3d_action(s2_pend)
        add_vector_to_group(project, g_s2, s2_pend, visible=True, show_count=True)
        print(f"Added Stage2_Pending_VLM_Queue ({s2_pend.featureCount()} features)")

        s2_all = require_vector_layer(
            f"{STAGE2_GPKG}|layername=sam2_candidates_p90",
            "Stage2_All_Candidates_p90",
        )
        s2_all.setRenderer(
            QgsCategorizedSymbolRenderer(
                "prefilter_tag",
                [
                    QgsRendererCategory(
                        "pending_vlm",
                        make_fill_symbol("255,0,255,35", "#ff00ff", 0.6),
                        "pending_vlm",
                    ),
                    QgsRendererCategory(
                        "ampliacion_o_solape_catastro",
                        make_fill_symbol("139,92,246,60", "#8b5cf6", 0.65),
                        "ampliacion_o_solape_catastro (>50 m2)",
                    ),
                    QgsRendererCategory(
                        "hsv_ghost_pool",
                        make_fill_symbol("6,182,212,45", "#06b6d4", 0.55),
                        "Detected Swimming Pool (HSV)",
                    ),
                ],
            )
        )
        add_google_earth_3d_action(s2_all)
        add_vector_to_group(project, g_s2, s2_all, visible=False, show_count=True)
        print(f"Added Stage2_All_Candidates_p90 ({s2_all.featureCount()} features)")

        # 3. Context - GRAFCAN Callejero & POI (above Stage 0 so labels stay crisp)
        g_ctx = root.addGroup("Context - GRAFCAN Callejero & POI")
        callejero_overlay_uri = (
            "contextualWMSLegend=0&crs=EPSG:32628&dpiMode=7&featureCount=10&format=image/png"
            "&layers=VIAS&layers=NUMP&layers=POI&layers=TEXTOS&layers=TOPO"
            "&styles=&styles=&styles=&styles=&styles=&tilePixelRatio=0"
            "&url=https://idecan2.grafcan.es/ServicioWMS/Callejero"
        )
        cal_overlay = QgsRasterLayer(callejero_overlay_uri, "GRAFCAN_Callejero_POI_Overlay", "wms")
        if not cal_overlay.isValid():
            print("WARN: GRAFCAN_Callejero_POI_Overlay invalid!")
        project.addMapLayer(cal_overlay, False)
        n_cal_ov = g_ctx.addLayer(cal_overlay)
        n_cal_ov.setItemVisibilityChecked(True)
        print(f"Added GRAFCAN_Callejero_POI_Overlay (valid={cal_overlay.isValid()})")

        callejero_full_uri = (
            "contextualWMSLegend=0&crs=EPSG:32628&dpiMode=7&featureCount=10&format=image/png"
            "&layers=WMS_CA&styles=&tilePixelRatio=0"
            "&url=https://idecan2.grafcan.es/ServicioWMS/Callejero"
        )
        cal_full = QgsRasterLayer(callejero_full_uri, "GRAFCAN_Callejero_Full", "wms")
        if not cal_full.isValid():
            print("WARN: GRAFCAN_Callejero_Full invalid!")
        project.addMapLayer(cal_full, False)
        n_cal_full = g_ctx.addLayer(cal_full)
        n_cal_full.setItemVisibilityChecked(False)
        print(f"Added GRAFCAN_Callejero_Full (valid={cal_full.isValid()})")

        # 0. Reversed Workflow - ENP Vacation-Home Audit (VV / Places -> CLA + Catastro)
        enp_vv_audit_layer = None
        if os.path.exists(ENP_VV_AUDIT_GPKG):
            enp_vv_audit_layer = QgsVectorLayer(
                f"{ENP_VV_AUDIT_GPKG}|layername=enp_vacation_audit",
                "ENP_Vacation_Audit_Reversed",
                "ogr",
            )
            enp_vv_circles = QgsVectorLayer(
                f"{ENP_VV_AUDIT_GPKG}|layername=search_circles",
                "ENP_Vacation_Audit_SearchCircles",
                "ogr",
            )
            if enp_vv_audit_layer.isValid():
                g_rev = root.addGroup("Reversed Workflow - ENP Vacation Audit")
                rev_cats = [
                    (
                        "shadow_unregistered",
                        QgsMarkerSymbol.createSimple(
                            {"name": "star", "color": "#dc2626", "outline_color": "#ffffff", "outline_width": "0.5", "size": "5.2"}
                        ),
                        "Shadow Unregistered (Google Maps only)",
                    ),
                    (
                        "registered_and_listed",
                        QgsMarkerSymbol.createSimple(
                            {"name": "diamond", "color": "#f59e0b", "outline_color": "#1e293b", "outline_width": "0.5", "size": "4.6"}
                        ),
                        "Registered VV & Listed Online",
                    ),
                    (
                        "registered_only",
                        QgsMarkerSymbol.createSimple(
                            {"name": "circle", "color": "#2563eb", "outline_color": "#ffffff", "outline_width": "0.4", "size": "3.6"}
                        ),
                        "Registered VV Only",
                    ),
                    (
                        "suspected_misplaced_pin",
                        QgsMarkerSymbol.createSimple(
                            {"name": "cross2", "color": "#64748b", "outline_color": "#ffffff", "outline_width": "0.3", "size": "3.0"}
                        ),
                        "Misplaced Pin (visually discarded)",
                    ),
                    (
                        "urban_boundary_overlap",
                        QgsMarkerSymbol.createSimple(
                            {"name": "square", "color": "#94a3b8", "outline_color": "#ffffff", "outline_width": "0.25", "size": "2.4"}
                        ),
                        "Urban Edge Overlap (SUC/SUSNO)",
                    ),
                ]
                enp_vv_audit_layer.setRenderer(
                    QgsCategorizedSymbolRenderer(
                        "listing_status",
                        [QgsRendererCategory(val, sym, lbl) for val, sym, lbl in rev_cats],
                    )
                )
                apply_simple_labeling(enp_vv_audit_layer, "display_name", "#7c2d12", 8.5, min_scale_denom=80000.0)
                rev_tip = (
                    '<div style="width:340px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
                    'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
                    '<div style="background:#9a3412;color:#ffffff;padding:5px 8px;">'
                    '<b>#[% "rank" %] [% "display_name" %]</b> (Risk [% "risk_score" %])</div>'
                    '<div style="padding:6px 8px;line-height:1.4;">'
                    'Status: <b>[% "listing_status" %]</b> | CEE: <b>[% "flag_unfinished_no_cee" %]</b><br/>'
                    'ENP: [% "enp_name" %] (dist [% "dist_enp_m" %] m) | CLA: <b>[% "cla_zone" %]</b><br/>'
                    'REFCAT: <b>[% "bld_refcat" %]</b> ([% coalesce("bld_current_use", \'-\') %], [% coalesce("bld_year", \'-\') %])<br/>'
                    'OVC: [% coalesce("ovc_use", \'-\') %] | [% coalesce("ovc_built_m2", \'-\') %] m2<br/>'
                    'VV: [% coalesce(nullif("vv_id", \'\'), \'NONE\') %] ([% coalesce("vv_plazas", \'-\') %] plazas) | '
                    'Official CEE: <b>[% CASE WHEN "has_official_cee" THEN "cee_rating" || \' (#\' || "cee_reg_num" || \')\' ELSE \'NO (0)\' END %]</b>'
                    "</div></div>"
                )
                enable_map_tip(enp_vv_audit_layer, rev_tip)
                add_google_earth_3d_action(enp_vv_audit_layer)
                add_vector_to_group(project, g_rev, enp_vv_audit_layer, visible=True, show_count=True)
                print(f"Added ENP_Vacation_Audit_Reversed ({enp_vv_audit_layer.featureCount()} features)")

                if enp_vv_circles.isValid():
                    enp_vv_circles.renderer().setSymbol(
                        make_fill_symbol("245,158,11,18", "#d97706", 0.45, outline_style="dot")
                    )
                    add_vector_to_group(project, g_rev, enp_vv_circles, visible=False, show_count=True)
                    print(f"Added ENP_Vacation_Audit_SearchCircles ({enp_vv_circles.featureCount()} features)")

        # 3b. Context - Viviendas Vacacionales (Gobierno de Canarias)
        if os.path.exists(VV_GPKG):
            vv_enp = QgsVectorLayer(f"{VV_GPKG}|layername=vv_tenerife_enp", "VV_Inside_Tenerife_ENP", "ogr")
            vv_sr = QgsVectorLayer(f"{VV_GPKG}|layername=vv_coastal_sr", "VV_Inside_Coastal_SR", "ogr")
            vv_all = QgsVectorLayer(f"{VV_GPKG}|layername=vv_tenerife_all", "VV_Tenerife_All_30k", "ogr")
            if vv_enp.isValid() and vv_sr.isValid() and vv_all.isValid():
                g_vv = root.addGroup("Context - Viviendas Vacacionales (Gobierno de Canarias)")
                vv_tip = (
                    '<div style="width:290px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
                    'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
                    '<div style="background:#7c3aed;color:#ffffff;padding:5px 8px;">'
                    '<b>[% coalesce(nullif("nombre", \'\'), "id") %]</b></div>'
                    '<div style="padding:6px 8px;line-height:1.4;">'
                    'ID: [% "id" %] | Plazas: <b>[% "plazas" %]</b><br/>'
                    '[% "municipio" %] | [% "direccion" %]<br/>'
                    'ENP: [% coalesce(nullif("enp_name", \'\'), \'-\') %]<br/>'
                    'Zona SR: [% coalesce(nullif("sr_zone", \'\'), \'-\') %]'
                    "</div></div>"
                )
                vv_enp.renderer().setSymbol(
                    QgsMarkerSymbol.createSimple(
                        {"name": "diamond", "color": "#7c3aed", "outline_color": "#ffffff", "outline_width": "0.4", "size": "3.4"}
                    )
                )
                enable_map_tip(vv_enp, vv_tip)
                add_google_earth_3d_action(vv_enp)
                add_vector_to_group(project, g_vv, vv_enp, visible=True, show_count=True)
                print(f"Added VV_Inside_Tenerife_ENP ({vv_enp.featureCount()} features)")

                vv_sr.renderer().setSymbol(
                    QgsMarkerSymbol.createSimple(
                        {"name": "circle", "color": "#db2777", "outline_color": "#ffffff", "outline_width": "0.3", "size": "2.4"}
                    )
                )
                enable_map_tip(vv_sr, vv_tip)
                add_google_earth_3d_action(vv_sr)
                add_vector_to_group(project, g_vv, vv_sr, visible=True, show_count=True)
                print(f"Added VV_Inside_Coastal_SR ({vv_sr.featureCount()} features)")

                vv_all.renderer().setSymbol(
                    QgsMarkerSymbol.createSimple(
                        {"name": "circle", "color": "13,148,136,160", "outline_color": "#0f766e", "outline_width": "0.15", "size": "1.6"}
                    )
                )
                enable_map_tip(vv_all, vv_tip)
                add_vector_to_group(project, g_vv, vv_all, visible=False, show_count=True)
                print(f"Added VV_Tenerife_All_30k ({vv_all.featureCount()} features)")

                if os.path.exists(NOVV_GPKG):
                    novv_sr = QgsVectorLayer(f"{NOVV_GPKG}|layername=alojamientos_novv_sr", "Alojamientos_NoVV_Suelo_Rustico_SRXX", "ogr")
                    novv_all = QgsVectorLayer(f"{NOVV_GPKG}|layername=alojamientos_novv_all", "Alojamientos_NoVV_Tenerife_All", "ogr")
                    novv_tip = (
                        '<div style="width:310px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
                        'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;">'
                        '<div style="background:#0f766e;color:#ffffff;padding:5px 8px;">'
                        '<b>[% "nombre" %]</b> ([% "tipologia" %])</div>'
                        '<div style="padding:6px 8px;line-height:1.4;">'
                        'ID: [% "est_id" %] | Plazas: <b>[% "plazas" %]</b><br/>'
                        '[% "municipio" %] | [% "direccion" %]<br/>'
                        'CLA: <b>[% coalesce(nullif("cla_zone", \'\'), \'-\') %]</b> ([% "sr_bucket" %])<br/>'
                        'ENP: [% coalesce(nullif("enp_name", \'\'), \'-\') %] | CEE: <b>[% CASE WHEN "has_official_cee" THEN "cee_rating" ELSE \'NO\' END %]</b>'
                        "</div></div>"
                    )
                    if novv_sr.isValid():
                        sr_cats = [
                            ("SRPN", "#dc2626", "SRPN (Proteccion Natural)"),
                            ("SRPA", "#d97706", "SRPA (Proteccion Agraria)"),
                            ("SRPP", "#9333ea", "SRPP (Proteccion Paisajistica)"),
                            ("SRPT", "#ea580c", "SRPT (Proteccion Territorial)"),
                            ("SRAR", "#0d9488", "SRAR (Asentamiento Rural)"),
                            ("SRPC", "#0284c7", "SRPC (Proteccion Costera)"),
                            ("SRPI", "#475569", "SRPI (Infraestructuras)"),
                        ]
                        novv_sr.setRenderer(
                            QgsCategorizedSymbolRenderer(
                                "sr_bucket",
                                [
                                    QgsRendererCategory(
                                        k,
                                        QgsMarkerSymbol.createSimple(
                                            {"name": "triangle", "color": col, "outline_color": "#ffffff", "outline_width": "0.4", "size": "4.0"}
                                        ),
                                        lbl,
                                    )
                                    for k, col, lbl in sr_cats
                                ],
                            )
                        )
                        enable_map_tip(novv_sr, novv_tip)
                        add_google_earth_3d_action(novv_sr)
                        add_vector_to_group(project, g_vv, novv_sr, visible=True, show_count=True)
                        print(f"Added Alojamientos_NoVV_Suelo_Rustico_SRXX ({novv_sr.featureCount()} features)")
                    if novv_all.isValid():
                        novv_all.renderer().setSymbol(
                            QgsMarkerSymbol.createSimple(
                                {"name": "triangle", "color": "37,99,235,170", "outline_color": "#ffffff", "outline_width": "0.25", "size": "2.4"}
                            )
                        )
                        enable_map_tip(novv_all, novv_tip)
                        add_google_earth_3d_action(novv_all)
                        add_vector_to_group(project, g_vv, novv_all, visible=False, show_count=True)
                        print(f"Added Alojamientos_NoVV_Tenerife_All ({novv_all.featureCount()} features)")

        # 4. Stage 0 - Catastro & Protected Areas
        g_s0 = root.addGroup("Stage 0 - Catastro & Protected Areas")

        enp_reserves = require_vector_layer(ENP_SHP, "EENNPP_Natural_Reserves_Only")
        enp_reserves.setSubsetString("\"codigo\" LIKE 'T-%' AND \"categoria\" LIKE 'Reserva Natural%'")
        enp_reserves.setRenderer(
            QgsCategorizedSymbolRenderer(
                "categoria",
                [
                    QgsRendererCategory(
                        "Reserva Natural Integral",
                        make_fill_symbol("6,78,59,45", "#064e3b", 1.1, outline_style="solid"),
                        "Reserva Natural Integral",
                    ),
                    QgsRendererCategory(
                        "Reserva Natural Especial",
                        make_fill_symbol("5,150,105,35", "#047857", 1.0, outline_style="solid"),
                        "Reserva Natural Especial",
                    ),
                ],
            )
        )
        apply_simple_labeling(enp_reserves, "nombre", "#064e3b", 9.5, min_scale_denom=200000.0)
        enable_map_tip(
            enp_reserves,
            '<div style="width:280px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
            'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;padding:6px 8px;">'
            '<b>[% "nombre" %]</b><br/>[% "categoria" %] ([% "codigo" %])</div>',
        )
        add_vector_to_group(project, g_s0, enp_reserves, visible=True, show_count=True)
        print(f"Added EENNPP_Natural_Reserves_Only ({enp_reserves.featureCount()} features)")

        enp_all = require_vector_layer(ENP_SHP, "EENNPP_Tenerife_All")
        enp_all.setSubsetString("\"codigo\" LIKE 'T-%'")
        enp_cats = [
            ("Reserva Natural Integral", "6,78,59,28", "#064e3b"),
            ("Reserva Natural Especial", "5,150,105,24", "#059669"),
            ("Parque Nacional", "15,118,110,24", "#0f766e"),
            ("Parque Natural", "22,163,74,24", "#16a34a"),
            ("Parque Rural", "101,163,13,22", "#65a30d"),
            ("Monumento Natural", "217,119,6,26", "#d97706"),
            ("Paisaje Protegido", "13,148,136,22", "#0d9488"),
            ("Sitio de Interés Científico", "37,99,235,26", "#2563eb"),
        ]
        enp_all.setRenderer(
            QgsCategorizedSymbolRenderer(
                "categoria",
                [
                    QgsRendererCategory(
                        cat_name,
                        make_fill_symbol(fill_rgba, stroke_hex, 0.75, outline_style="dash"),
                        cat_name,
                    )
                    for cat_name, fill_rgba, stroke_hex in enp_cats
                ],
            )
        )
        apply_simple_labeling(enp_all, "nombre", "#065f46", 8.5, min_scale_denom=120000.0)
        enable_map_tip(
            enp_all,
            '<div style="width:280px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
            'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;padding:6px 8px;">'
            '<b>[% "nombre" %]</b><br/>[% "categoria" %] ([% "codigo" %])</div>',
        )
        add_vector_to_group(project, g_s0, enp_all, visible=True, show_count=True)
        print(f"Added EENNPP_Tenerife_All ({enp_all.featureCount()} features)")

        s0_blds = require_vector_layer(
            f"{STAGE0_GPKG}|layername=sr_buildings_flagged",
            "Stage0_Catastro_SR_Buildings",
        )
        s0_root = QgsRuleBasedRenderer.Rule(None)
        r_enp = QgsRuleBasedRenderer.Rule(
            make_fill_symbol("220,38,38,130", "#991b1b", 0.7),
            0,
            0,
            "\"enp_name\" <> '' AND \"enp_name\" IS NOT NULL",
            "Catastro Building in ENP",
        )
        r_res = QgsRuleBasedRenderer.Rule(
            make_fill_symbol("239,68,68,70", "#ef4444", 0.45),
            0,
            0,
            "\"currentUse\" = '1_residential' AND (\"enp_name\" = '' OR \"enp_name\" IS NULL)",
            "1_residential (SR)",
        )
        r_oth = QgsRuleBasedRenderer.Rule(
            make_fill_symbol("249,115,22,55", "#f97316", 0.35),
            0,
            0,
            "ELSE",
            "Other SR Catastro Building",
        )
        r_oth.setIsElse(True)
        s0_root.appendChild(r_enp)
        s0_root.appendChild(r_res)
        s0_root.appendChild(r_oth)
        s0_blds.setRenderer(QgsRuleBasedRenderer(s0_root))
        enable_map_tip(
            s0_blds,
            '<div style="width:300px;font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
            'color:#0f172a;background:#ffffff;border:1px solid #cbd5e1;padding:6px 8px;line-height:1.4;">'
            '<b>[% "reference" %]</b><br/>'
            '[% "municipio" %] | [% coalesce("currentUse", \'-\') %]<br/>'
            'Area: [% round("area_m2", 1) %] m2 | Zone: [% coalesce("ETIQUETA", \'SR\') %]<br/>'
            'Built: [% coalesce("construction_year", \'-\') %] ([% coalesce("era_band", \'-\') %])<br/>'
            'ENP: [% coalesce(nullif("enp_name", \'\'), \'-\') %]</div>',
        )
        add_google_earth_3d_action(s0_blds)
        add_vector_to_group(project, g_s0, s0_blds, visible=True, show_count=True)
        print(f"Added Stage0_Catastro_SR_Buildings ({s0_blds.featureCount()} features)")

        zones = require_vector_layer(
            f"{STAGE0_GPKG}|layername=coastal_zones_2500m",
            "Coastal_Zones_2500m",
        )
        zones.renderer().setSymbol(
            make_fill_symbol("0,0,0,0", "#0ea5e9", 0.7, fill_style="no", outline_style="dash")
        )
        apply_simple_labeling(zones, "municipio", "#0369a1", 9.0)
        add_vector_to_group(project, g_s0, zones, visible=True, show_count=True)
        print(f"Added Coastal_Zones_2500m ({zones.featureCount()} features)")

        cla = require_vector_layer(
            f"{STAGE0_GPKG}|layername=cla_coastal_sr",
            "CLA_Coastal_SR_Collapsed",
        )
        cla.setRenderer(build_cla_renderer(cla))
        cla.setOpacity(0.45)
        add_vector_to_group(project, g_s0, cla, visible=True, show_count=True)

        # 5. Stage 1 - Orthophoto Basemap
        g_s1 = root.addGroup("Stage 1 - Orthophoto Basemap")
        vrt_layer = QgsRasterLayer(MASTER_VRT, "GRAFCAN_Cascading_Ortho_125mm", "gdal")
        if not vrt_layer.isValid():
            raise RuntimeError(f"Invalid raster layer 'GRAFCAN_Cascading_Ortho_125mm': {MASTER_VRT}")
        project.addMapLayer(vrt_layer, False)
        n_vrt = g_s1.addLayer(vrt_layer)
        n_vrt.setItemVisibilityChecked(True)
        print(f"Added GRAFCAN_Cascading_Ortho_125mm (valid={vrt_layer.isValid()})")

        # 6. Spatial Bookmarks (Ctrl+7 inside QGIS Desktop)
        bm_mgr = project.bookmarkManager()
        bm_mgr.clear()
        bm_count = 0

        if stage3_enp is not None:
            field_names = {f.name() for f in stage3_enp.fields()}
            for feat in stage3_enp.getFeatures():
                vcls = str(feat["vlm_class"] or "")
                if vcls not in ("vivienda", "almacen_o_cobertizo"):
                    continue
                gid = int(feat["global_det_id"])
                enp_name = str(feat["enp_name"] or "")
                muni = str(feat["municipio"] or "")
                area = float(feat["area_m2"] or 0.0)
                short_place = muni
                if "osm_name" in field_names and feat["osm_name"]:
                    short_place = str(feat["osm_name"]).strip()[:28]
                bm = QgsBookmark()
                if vcls == "vivienda":
                    bm.setGroup("ENP - Viviendas")
                    bm.setName(f"GID {gid} | {enp_name} | {short_place} ({area:.0f} m2)")
                else:
                    bm.setGroup("ENP - Almacenes")
                    bm.setName(f"GID {gid} | {enp_name} ({area:.0f} m2)")
                ext_bm = QgsRectangle(feat.geometry().boundingBox())
                ext_bm.grow(85.0)
                bm.setExtent(QgsReferencedRectangle(ext_bm, crs_4083))
                bm_mgr.addBookmark(bm)
                bm_count += 1

        enp_xform = QgsCoordinateTransform(enp_reserves.crs(), crs_4083, project)
        for feat in enp_reserves.getFeatures():
            bm = QgsBookmark()
            bm.setGroup("ENP - Natural Reserves")
            bm.setName(f"{feat['nombre']} ({feat['codigo']})")
            ext_bm = enp_xform.transformBoundingBox(feat.geometry().boundingBox())
            ext_bm.grow(300.0)
            bm.setExtent(QgsReferencedRectangle(ext_bm, crs_4083))
            bm_mgr.addBookmark(bm)
            bm_count += 1

        if agri_pool_layer is not None:
            for feat in agri_pool_layer.getFeatures():
                enp_name = str(feat["enp_name"] or "").strip()
                if not enp_name:
                    continue
                bm = QgsBookmark()
                bm.setGroup("ENP - Agri + Pool Suspects")
                bm.setName(f"{feat['reference']} | {enp_name} | pool {float(feat['max_pool_m2'] or 0):.0f} m2")
                ext_bm = QgsRectangle(feat.geometry().boundingBox())
                ext_bm.grow(85.0)
                bm.setExtent(QgsReferencedRectangle(ext_bm, crs_4083))
                bm_mgr.addBookmark(bm)
                bm_count += 1

        if enp_vv_audit_layer is not None:
            for feat in enp_vv_audit_layer.getFeatures():
                status = str(feat["listing_status"] or "")
                if status in ("suspected_misplaced_pin", "urban_boundary_overlap"):
                    continue
                bm = QgsBookmark()
                bm.setGroup("ENP - Reversed Vacation Audit")
                bm.setName(
                    f"#{int(feat['rank'])} {str(feat['display_name'])[:26]} | {feat['enp_name']} (Risk {int(feat['risk_score'])})"
                )
                ext_bm = QgsRectangle(feat.geometry().boundingBox())
                ext_bm.grow(110.0)
                bm.setExtent(QgsReferencedRectangle(ext_bm, crs_4083))
                bm_mgr.addBookmark(bm)
                bm_count += 1

        print(f"Added Spatial Bookmarks: {bm_count}")

        # Default view extent: coastal_zones_2500m expanded by 2000 m
        ext = QgsRectangle(zones.extent())
        ext.grow(2000.0)
        project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext, crs_4083))

        ok = project.write(OUT_QGS)
        if not ok or not os.path.exists(OUT_QGS) or os.path.getsize(OUT_QGS) == 0:
            raise RuntimeError(f"Failed to write QGIS project: {OUT_QGS}")
        print(f"Saved QGIS project: {OUT_QGS} ({os.path.getsize(OUT_QGS):,} bytes)")
        return 0
    finally:
        qgs.exitQgis()


if __name__ == "__main__":
    raise SystemExit(main())
