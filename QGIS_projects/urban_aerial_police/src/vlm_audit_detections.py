"""Stage 3: VLM False-Positive Killer (dual backend: local Qwen2.5-VL / Gemini API).

Renders crisp 512x512 px 12.5 cm/px orthophoto audit cards for every Stage 2
detection (unfilled magenta AI outline + red nearby Catastro footprints),
classifies each card into a structured urban-planning schema, persists
resumable results per backend in JSONL caches, and writes uniquely named
layers into Stage3_VLM_Verified.gpkg for side-by-side comparison in QGIS.

Never prints or logs GEMINI_API_KEY.
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import gc
import io
import json
import os
import re
import subprocess
import threading
import time
from typing import Dict, List, Optional, Tuple

import cv2
import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import box
import yaml


VLM_CLASSES = [
    "vivienda",
    "almacen_o_cobertizo",
    "no_edificacion_fp",
]

REAL_BUILDING_CLASSES = {"vivienda", "almacen_o_cobertizo"}

VLM_SCHEMA = {
    "type": "object",
    "properties": {
        "roof_obs": {"type": "string"},
        "context_obs": {"type": "string"},
        "vlm_class": {"type": "string", "enum": VLM_CLASSES},
        "is_real_building": {"type": "boolean"},
        "confidence": {"type": "number"},
        "reason_es": {"type": "string"},
    },
    "required": [
        "roof_obs",
        "context_obs",
        "vlm_class",
        "is_real_building",
        "confidence",
        "reason_es",
    ],
}

SYSTEM_PROMPT = (
    "You are a technical urban-planning inspector in Tenerife (Canary Islands). "
    "Examine the high-resolution aerial orthophoto (12.5 cm/px) centered on the "
    "MAGENTA polygon (candidate unmapped structure). "
    "Thin RED outlines mark buildings already registered in Catastro (may be shifted 1-2 m).\n\n"
    "Card layout:\n"
    "- LEFT panel (CLOSE-UP): tight crop centered on the MAGENTA polygon.\n"
    "- RIGHT panel (CONTEXT): wide surrounding buffer (84-130 m) showing the parcel and yard; "
    "a thin YELLOW box marks the left close-up window.\n\n"
    "Classify ONLY what is inside the MAGENTA polygon into ONE of these 3 classes, combining "
    "roof appearance (LEFT) with surrounding parcel/yard context (RIGHT):\n"
    "- vivienda: habitable dwelling, bungalow, mobile-home residence, or residential extension. "
    "Dwelling roof clues: multi-sloped (pitched/tiled) roof, flat roof painted green, or solar "
    "panels on the roof (storehouses have no refrigeration/power need for solar panels). "
    "Dwelling context clues (RIGHT panel): swimming pool or small 2-3 m round pool/jacuzzi, "
    "palms, trees, green grass, ornamental vegetation, parasols, parked cars, paved driveway, "
    "garage, or residential cluster. (Canary Islands habitability minimum is ~25 m2 useful / "
    "~30 m2 roof, though small informal dwellings occur when residential cues are clear.)\n"
    "- almacen_o_cobertizo: non-residential shed, storehouse, barn, shipping container, "
    "agricultural warehouse, or open-sided garage/carport canopy straddling a track or driveway. "
    "Clues: unpainted grey/weathered/corrugated metal roof, container or canopy shape, unpaved "
    "dirt/gravel yard with rubbish, scrap, debris, stacked materials, agricultural machinery, "
    "banana/crop plots, or greenhouses, lacking solar panels, green roof, pool/jacuzzi, "
    "ornamental garden, or parasol.\n"
    "- no_edificacion_fp: false positive / non-building - magenta polygon does NOT enclose a "
    "solid roofed building (includes swimming pool/water basin alone, empty concrete slab or open "
    "garden patio even with a parasol/plants, dry irrigation tank, road, parking lot, bare "
    "dirt/weeds, shadow, trees, or agricultural plastic greenhouse/shade-net).\n\n"
    "Rules:\n"
    "- is_real_building = true ONLY for vivienda or almacen_o_cobertizo.\n"
    "- Express uncertainty with lower confidence (0.0 to 1.0).\n"
    "- roof_obs: short factual English phrase describing what is inside the magenta outline.\n"
    "- context_obs: short factual English phrase describing the surroundings in the right panel.\n"
    "- reason_es: exactly 1 concise Spanish sentence combining roof and context evidence."
)


def load_config(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def resolve_path(base_dir: str, p: str) -> str:
    return p if os.path.isabs(p) else os.path.join(base_dir, p)


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_geom_outline(
    draw: ImageDraw.ImageDraw,
    geom,
    world_to_px,
    color: Tuple[int, int, int],
    width: int,
) -> None:
    if geom is None or geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        polys = [geom]
    elif geom.geom_type == "MultiPolygon":
        polys = list(geom.geoms)
    elif hasattr(geom, "geoms"):
        polys = [g for g in geom.geoms if g.geom_type == "Polygon"]
    else:
        polys = []
    for poly in polys:
        ext_pts = [world_to_px(x, y) for x, y in poly.exterior.coords]
        if len(ext_pts) >= 2:
            draw.line(ext_pts, fill=color, width=width, joint="curve")
        for ring in poly.interiors:
            int_pts = [world_to_px(x, y) for x, y in ring.coords]
            if len(int_pts) >= 2:
                draw.line(int_pts, fill=color, width=max(1, width - 1), joint="curve")


def _render_panel(
    src: rasterio.DatasetReader,
    row,
    bld_gdf: gpd.GeoDataFrame,
    panel_px: int,
    pad_m: float,
    min_span_m: float,
    max_span_m: float,
    mag_width: int,
    header_text: str,
    font,
    highlight_box: Optional[Tuple[float, float, float, float]] = None,
) -> Tuple[Image.Image, Tuple[float, float, float, float], float]:
    cb = src.bounds
    minx, miny, maxx, maxy = row.geometry.bounds
    cx = 0.5 * (minx + maxx)
    cy = 0.5 * (miny + maxy)
    span = min(max(max(maxx - minx, maxy - miny) + 2.0 * pad_m, min_span_m), max_span_m)
    half = span * 0.5

    cminx = max(cb.left, cx - half)
    cmaxx = min(cb.right, cx + half)
    cminy = max(cb.bottom, cy - half)
    cmaxy = min(cb.top, cy + half)
    w_m = cmaxx - cminx
    h_m = cmaxy - cminy

    win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
    rgb = src.read([1, 2, 3], window=win)
    img = Image.fromarray(np.transpose(rgb, (1, 2, 0)), mode="RGB").resize(
        (panel_px, panel_px), Image.Resampling.BILINEAR
    )
    draw = ImageDraw.Draw(img)

    def world_to_px(x: float, y: float) -> Tuple[float, float]:
        return ((x - cminx) / max(w_m, 1e-6) * panel_px, (cmaxy - y) / max(h_m, 1e-6) * panel_px)

    nearby = bld_gdf[bld_gdf.geometry.intersects(box(cminx, cminy, cmaxx, cmaxy))]
    for bg in nearby.geometry:
        draw_geom_outline(draw, bg, world_to_px, color=(255, 59, 48), width=2 if mag_width >= 3 else 1)

    if highlight_box is not None:
        hx0, hy0, hx1, hy1 = highlight_box
        p0 = world_to_px(hx0, hy1)
        p1 = world_to_px(hx1, hy0)
        draw.rectangle([p0, p1], outline=(255, 255, 140), width=1)

    draw_geom_outline(draw, row.geometry, world_to_px, color=(255, 0, 255), width=mag_width)

    bar_w = min(panel_px, max(180, len(header_text) * 8 + 16))
    draw.rectangle((0, 0, bar_w, 26), fill=(15, 23, 42))
    draw.text((8, 5), header_text, fill=(255, 255, 255), font=font)
    return img, (cminx, cminy, cmaxx, cmaxy), max(w_m, h_m)


def render_audit_card(
    src: rasterio.DatasetReader,
    row,
    bld_gdf: gpd.GeoDataFrame,
    crop_px: int,
    pad_m: float,
    max_crop_m: float,
    out_path: str,
    font,
    card_mode: str = "single",
    panel_px: int = 448,
    close_pad_m: float = 8.0,
    close_min_m: float = 22.0,
    close_max_m: float = 48.0,
    context_pad_m: float = 36.0,
    context_min_m: float = 84.0,
    context_max_m: float = 130.0,
) -> None:
    det_id = int(row["det_id"])
    area_m2 = float(row["area_m2"])
    etiq = str(row.get("ETIQUETA") or "SR")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    if card_mode == "dual_context":
        left_header = f"CLOSE-UP | ID {det_id} | {area_m2:.0f} m2 | {etiq}"
        left_img, left_bounds, _ = _render_panel(
            src, row, bld_gdf, panel_px, close_pad_m, close_min_m, close_max_m, 3, left_header, font
        )
        right_img, _, ctx_span = _render_panel(
            src,
            row,
            bld_gdf,
            panel_px,
            context_pad_m,
            context_min_m,
            context_max_m,
            2,
            f"CONTEXT ({context_pad_m:.0f} m buf)",
            font,
            highlight_box=left_bounds,
        )
        # Update right header with actual rendered buffer span
        rdraw = ImageDraw.Draw(right_img)
        rheader = f"CONTEXT ({ctx_span:.0f} m buffer)"
        rbar_w = min(panel_px, max(180, len(rheader) * 8 + 16))
        rdraw.rectangle((0, 0, rbar_w, 26), fill=(15, 23, 42))
        rdraw.text((8, 5), rheader, fill=(255, 255, 255), font=font)

        canvas = Image.new("RGB", (panel_px * 2 + 4, panel_px), color=(15, 23, 42))
        canvas.paste(left_img, (0, 0))
        canvas.paste(right_img, (panel_px + 4, 0))
        canvas.save(out_path, format="JPEG", quality=86)
        return

    header = f"ID {det_id} | {area_m2:.0f} m2 | {etiq}"
    img, _, _ = _render_panel(src, row, bld_gdf, crop_px, pad_m, 34.0, max_crop_m, 3, header, font)
    img.save(out_path, format="JPEG", quality=85)


def load_cache(cache_path: str) -> Dict[int, Dict]:
    cached: Dict[int, Dict] = {}
    if not os.path.exists(cache_path):
        return cached
    with open(cache_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if "det_id" in rec and "vlm_class" in rec:
                    cached[int(rec["det_id"])] = rec
            except Exception:
                continue
    return cached


def _extract_json_object(raw_text: str) -> Dict:
    txt = raw_text.strip()
    # Strip optional markdown code fences
    txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*```$", "", txt)
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise


def normalize_verdict(parsed: Dict, det_id: int, model_name: str, in_tok: int = 0, out_tok: int = 0) -> Dict:
    vcls = str(parsed.get("vlm_class", "no_edificacion_fp")).strip().lower()
    try:
        conf = float(parsed.get("confidence", 0.5))
    except (TypeError, ValueError):
        conf = 0.5
    conf = max(0.0, min(1.0, conf))
    if vcls not in VLM_CLASSES:
        vcls = "no_edificacion_fp"
        conf = min(conf, 0.35)
    reason = str(parsed.get("reason_es", "")).strip() or "Sin descripcion."
    roof_obs = str(parsed.get("roof_obs", "")).strip()
    context_obs = str(parsed.get("context_obs", "")).strip()
    return {
        "det_id": det_id,
        "roof_obs": roof_obs,
        "context_obs": context_obs,
        "vlm_class": vcls,
        "is_real_building": vcls in REAL_BUILDING_CLASSES,
        "confidence": round(conf, 3),
        "reason_es": reason,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "vlm_model": model_name,
    }


def compute_spectral_cues(
    src: rasterio.DatasetReader,
    geom,
    buffer_m: float = 25.0,
    near_min_cc_m2: float = 2.5,
) -> Dict[str, float]:
    b = geom.bounds
    cb = src.bounds
    cminx = max(cb.left, b[0] - buffer_m)
    cminy = max(cb.bottom, b[1] - buffer_m)
    cmaxx = min(cb.right, b[2] + buffer_m)
    cmaxy = min(cb.top, b[3] + buffer_m)
    win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
    rgb = np.transpose(src.read([1, 2, 3], window=win), (1, 2, 0))
    if rgb.size == 0:
        return {
            "pool_in_pct": 0.0,
            "pool_in_max_cc_m2": 0.0,
            "near_pool_25m_m2": 0.0,
            "green_roof_pct": 0.0,
        }
    wt = src.window_transform(win)
    px_m2 = abs(float(src.transform.a) * float(src.transform.e))
    inside = ~geometry_mask([geom], out_shape=rgb.shape[:2], transform=wt, all_touched=False)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    r_ch = rgb[:, :, 0].astype(np.int16)
    g_ch = rgb[:, :, 1].astype(np.int16)
    b_ch = rgb[:, :, 2].astype(np.int16)

    # Strict pool-blue mask (separates blue pools from teal/green painted roofs)
    pool_px = (h >= 96) & (h <= 128) & (s >= 60) & (v >= 75) & ((b_ch - g_ch) >= 5) & ((b_ch - r_ch) >= 25)
    green_roof_px = (h >= 65) & (h <= 95) & (s >= 35) & (v >= 70) & ((g_ch - r_ch) >= 10)

    n_in = max(int(inside.sum()), 1)
    p_in_mask = pool_px & inside
    pool_in_pct = 100.0 * int(p_in_mask.sum()) / n_in
    green_roof_pct = 100.0 * int((green_roof_px & inside).sum()) / n_in

    num_i, _, st_i, _ = cv2.connectedComponentsWithStats(p_in_mask.astype(np.uint8), connectivity=8)
    pool_in_max_cc_m2 = max(
        (float(st_i[i, cv2.CC_STAT_AREA]) * px_m2 for i in range(1, num_i)),
        default=0.0,
    )
    num_o, _, st_o, _ = cv2.connectedComponentsWithStats((pool_px & (~inside)).astype(np.uint8), connectivity=8)
    max_out_cc = max(
        (float(st_o[i, cv2.CC_STAT_AREA]) * px_m2 for i in range(1, num_o)),
        default=0.0,
    )
    near_pool_25m_m2 = max_out_cc if max_out_cc >= near_min_cc_m2 else 0.0

    return {
        "pool_in_pct": round(pool_in_pct, 2),
        "pool_in_max_cc_m2": round(pool_in_max_cc_m2, 2),
        "near_pool_25m_m2": round(near_pool_25m_m2, 2),
        "green_roof_pct": round(green_roof_pct, 2),
    }


def _format_metadata(
    det_id: int,
    area_m2: float,
    etiq: str,
    solidity: float,
    rect: float,
    cues: Optional[Dict[str, float]] = None,
) -> str:
    base = (
        f"Metadata: ID={det_id}, area={area_m2:.1f} m2, zone={etiq}, "
        f"solidity={solidity:.2f}, rectangularity={rect:.2f}"
    )
    if cues:
        near_p = float(cues.get("near_pool_25m_m2", 0.0))
        near_txt = f"{near_p:.1f} m2" if near_p >= 2.5 else "none"
        base += f", nearby_pool_or_jacuzzi_25m={near_txt}"
        gr_pct = float(cues.get("green_roof_pct", 0.0))
        if gr_pct >= 15.0:
            base += f", green_roof_pixels={gr_pct:.0f}%"
    return base + "."


def _get_gpu_temp_c() -> str:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[0].strip() + " C"
    except Exception:
        pass
    return "n/a"


def prepare_exemplars(
    cfg_exemplars: List[Dict],
    gdf_all: gpd.GeoDataFrame,
    src: rasterio.DatasetReader,
    bld_gdf: gpd.GeoDataFrame,
    cards_dir: str,
    card_kwargs: Dict,
    font,
    rebuild_cards: bool,
    pool_context_buf_m: float = 25.0,
    pool_near_min_cc_m2: float = 2.5,
) -> List[Dict]:
    exemplars: List[Dict] = []
    if not cfg_exemplars:
        return exemplars
    by_id = {int(r["det_id"]): r for _, r in gdf_all.iterrows()}
    for item in cfg_exemplars:
        did = int(item["det_id"])
        row = by_id.get(did)
        if row is None:
            print(f"  WARN: exemplar det_id={did} not found in input layer; skipping.")
            continue
        cp = os.path.join(cards_dir, f"det_{did:04d}.jpg")
        if rebuild_cards or not os.path.exists(cp):
            render_audit_card(src, row, bld_gdf, out_path=cp, font=font, **card_kwargs)
        cues = compute_spectral_cues(src, row.geometry, pool_context_buf_m, pool_near_min_cc_m2)
        sol = float(row["solidity"]) if "solidity" in row and row["solidity"] is not None else 0.0
        rect = (
            float(row["rectangularity"])
            if "rectangularity" in row and row["rectangularity"] is not None
            else 0.0
        )
        vcls = str(item["vlm_class"]).strip().lower()
        if vcls not in VLM_CLASSES:
            raise ValueError(f"Invalid exemplar vlm_class '{vcls}' for det_id={did}")
        conf = float(item.get("confidence", 0.92))
        ref_obj = {
            "roof_obs": str(item["roof_obs"]).strip(),
            "context_obs": str(item["context_obs"]).strip(),
            "vlm_class": vcls,
            "is_real_building": vcls in REAL_BUILDING_CLASSES,
            "confidence": round(conf, 2),
            "reason_es": str(item["reason_es"]).strip(),
        }
        exemplars.append(
            {
                "det_id": did,
                "vlm_class": vcls,
                "meta": _format_metadata(did, float(row["area_m2"]), str(row.get("ETIQUETA") or "SR"), sol, rect, cues),
                "card_path": cp,
                "assistant_json": json.dumps(ref_obj, ensure_ascii=False),
            }
        )
    return exemplars


def run_local_qwen_audits(
    jobs: List[Tuple[int, float, str, float, float, str]],
    model_name: str,
    cache_path: str,
    cached: Dict[int, Dict],
    load_in_4bit: bool = False,
    write_cache: bool = True,
    exemplars: Optional[List[Dict]] = None,
    few_shot_panel_px: int = 336,
    cues_by_id: Optional[Dict[int, Dict[str, float]]] = None,
) -> Tuple[int, int, List[Tuple[int, str]]]:
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    exemplars = exemplars or []
    t_load = time.time()
    torch.cuda.reset_peak_memory_stats()
    mode_label = "4-bit NF4" if load_in_4bit else "bf16"
    print(f"  Loading local VLM on CUDA ({mode_label}): {model_name} ...")
    processor = AutoProcessor.from_pretrained(model_name)
    if load_in_4bit:
        from transformers import BitsAndBytesConfig

        quant_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        model = AutoModelForImageTextToText.from_pretrained(
            model_name,
            quantization_config=quant_cfg,
            device_map="cuda",
            use_kernels=False,
        )
    else:
        model = AutoModelForImageTextToText.from_pretrained(
            model_name,
            dtype=torch.bfloat16,
            device_map="cuda",
            use_kernels=False,
        )
    model.eval()
    print(f"  Local VLM loaded in {time.time() - t_load:.1f}s")

    ex_images: Dict[int, Image.Image] = {}
    if exemplars:
        for ex in exemplars:
            im = Image.open(ex["card_path"]).convert("RGB")
            ex_w = few_shot_panel_px * 2 if im.width > im.height else few_shot_panel_px
            ex_images[ex["det_id"]] = im.resize((ex_w, few_shot_panel_px), Image.Resampling.LANCZOS)
        print(f"  Few-shot exemplars preloaded: {len(exemplars)} (panel={few_shot_panel_px}px)")

    total_in_tok = 0
    total_out_tok = 0
    failed: List[Tuple[int, str]] = []
    if write_cache:
        os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)

    json_hint = (
        "\n\nInspect the LEFT close-up first, then the RIGHT context buffer. "
        "Respond ONLY with a valid JSON object using this exact key order:\n"
        '{"roof_obs": "<short factual English description of what is visible inside the magenta outline>", '
        '"context_obs": "<short factual English description of what surrounds the structure in the right panel>", '
        '"vlm_class": "<one of: vivienda | almacen_o_cobertizo | no_edificacion_fp>", '
        '"is_real_building": <true or false>, '
        '"confidence": <number between 0.0 and 1.0>, '
        '"reason_es": "<exactamente una frase corta en espanol combinando tejado y entorno>"}'
    )

    with torch.inference_mode():
        for done, (det_id, area_m2, etiq, solidity, rect, card_path) in enumerate(jobs, start=1):
            try:
                pil_img = Image.open(card_path).convert("RGB")
                target_meta = _format_metadata(
                    det_id, area_m2, etiq, solidity, rect, (cues_by_id or {}).get(det_id)
                )
                if exemplars:
                    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                    imgs_ordered: List[Image.Image] = []
                    for ex in exemplars:
                        if ex["det_id"] == det_id:
                            continue
                        messages.append(
                            {
                                "role": "user",
                                "content": [
                                    {"type": "image"},
                                    {
                                        "type": "text",
                                        "text": f"Reference example.\n{ex['meta']}\nRespond with the JSON classification.",
                                    },
                                ],
                            }
                        )
                        messages.append(
                            {
                                "role": "assistant",
                                "content": [{"type": "text", "text": ex["assistant_json"]}],
                            }
                        )
                        imgs_ordered.append(ex_images[ex["det_id"]])
                    messages.append(
                        {
                            "role": "user",
                            "content": [
                                {"type": "image"},
                                {
                                    "type": "text",
                                    "text": f"Now classify this target.\n{target_meta}{json_hint}",
                                },
                            ],
                        }
                    )
                    imgs_ordered.append(pil_img)
                else:
                    prompt = f"{SYSTEM_PROMPT}\n\n{target_meta}{json_hint}"
                    messages = [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image"},
                                {"type": "text", "text": prompt},
                            ],
                        }
                    ]
                    imgs_ordered = [pil_img]

                text = processor.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                inputs = processor(
                    text=[text], images=imgs_ordered, padding=True, return_tensors="pt"
                ).to("cuda")
                in_len = int(inputs["input_ids"].shape[1])
                out_ids = model.generate(**inputs, max_new_tokens=220, do_sample=False)
                gen_ids = out_ids[:, in_len:]
                out_len = int(gen_ids.shape[1])
                raw_text = processor.batch_decode(
                    gen_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
                )[0]

                parsed = _extract_json_object(raw_text)
                rec = normalize_verdict(parsed, det_id, model_name, in_tok=in_len, out_tok=out_len)
                cached[det_id] = rec
                total_in_tok += in_len
                total_out_tok += out_len
                if write_cache:
                    with open(cache_path, "a", encoding="utf-8") as cf:
                        cf.write(json.dumps(rec, ensure_ascii=False) + "\n")

                if done <= 10 or done % 15 == 0 or done == len(jobs):
                    print(
                        f"  [{done}/{len(jobs)}] ID {det_id}: {rec['vlm_class']} "
                        f"(real={rec['is_real_building']}, conf={rec['confidence']}) | "
                        f"roof='{rec['roof_obs']}' | ctx='{rec['context_obs']}' -> {rec['reason_es']}"
                    )
            except Exception as exc:
                failed.append((det_id, str(exc)))
                print(f"  ERROR ID {det_id}: {exc}")

    peak_vram_gb = torch.cuda.max_memory_allocated() / 1e9
    gpu_temp = _get_gpu_temp_c()
    print(f"  Local GPU telemetry: peak_vram={peak_vram_gb:.2f} GB | temp={gpu_temp}")

    del model, processor
    gc.collect()
    torch.cuda.empty_cache()
    return total_in_tok, total_out_tok, failed


def _resize_jpeg_bytes(card_path: str, panel_px: int) -> str:
    im = Image.open(card_path).convert("RGB")
    w = panel_px * 2 if im.width > im.height else panel_px
    im = im.resize((w, panel_px), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def call_gemini_audit(
    client,
    model_name: str,
    jpeg_bytes: bytes,
    det_id: int,
    area_m2: float,
    etiq: str,
    solidity: float,
    rect: float,
    max_retries: int,
    exemplars: Optional[List[Dict]] = None,
    ex_b64_map: Optional[Dict[int, str]] = None,
    cues: Optional[Dict[str, float]] = None,
) -> Dict:
    inputs_list: List[Dict] = [{"type": "text", "text": SYSTEM_PROMPT}]
    if exemplars and ex_b64_map:
        for ex in exemplars:
            if ex["det_id"] == det_id:
                continue
            inputs_list.append(
                {
                    "type": "text",
                    "text": f"Reference example ({ex['meta']}):",
                }
            )
            inputs_list.append(
                {"type": "image", "data": ex_b64_map[ex["det_id"]], "mime_type": "image/jpeg"}
            )
            inputs_list.append(
                {"type": "text", "text": f"Reference JSON: {ex['assistant_json']}"}
            )
    target_meta = _format_metadata(det_id, area_m2, etiq, solidity, rect, cues)
    inputs_list.append({"type": "text", "text": f"Now classify this target ({target_meta}):"})
    b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
    inputs_list.append({"type": "image", "data": b64, "mime_type": "image/jpeg"})

    last_err: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            interaction = client.interactions.create(
                model=model_name,
                store=False,
                input=inputs_list,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": VLM_SCHEMA,
                },
            )
            parsed = json.loads(interaction.output_text or "")
            usage = getattr(interaction, "usage", None)
            in_tok = int(getattr(usage, "total_input_tokens", 0) or 0)
            out_tok = int(getattr(usage, "total_output_tokens", 0) or 0)
            return normalize_verdict(parsed, det_id, model_name, in_tok=in_tok, out_tok=out_tok)
        except Exception as exc:
            last_err = exc
            msg = str(exc)
            # Fail fast on hard auth or billing errors (401/402/403)
            if "401" in msg or "402" in msg or "403" in msg or "API_KEY_INVALID" in msg or "payment_required" in msg:
                raise
            wait_s = min(32.0, 2.0 * (2 ** (attempt - 1)))
            if attempt < max_retries:
                time.sleep(wait_s)
    raise RuntimeError(f"Gemini audit failed for det_id={det_id} after {max_retries} attempts: {last_err}")


def run_gemini_audits(
    jobs: List[Tuple[int, float, str, float, float, str]],
    model_name: str,
    cache_path: str,
    cached: Dict[int, Dict],
    workers: int,
    max_retries: int,
    exemplars: Optional[List[Dict]] = None,
    few_shot_panel_px: int = 336,
    write_cache: bool = True,
    cues_by_id: Optional[Dict[int, Dict[str, float]]] = None,
) -> Tuple[int, int, List[Tuple[int, str]]]:
    from google import genai

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        raise RuntimeError("Neither GEMINI_API_KEY nor GOOGLE_API_KEY is set in environment.")

    ex_b64_map: Dict[int, str] = {}
    if exemplars:
        for ex in exemplars:
            ex_b64_map[ex["det_id"]] = _resize_jpeg_bytes(ex["card_path"], few_shot_panel_px)

    client = genai.Client()
    total_in_tok = 0
    total_out_tok = 0
    failed: List[Tuple[int, str]] = []
    cache_lock = threading.Lock()
    if write_cache:
        os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {}
        for det_id, area_m2, etiq, solidity, rect, card_path in jobs:
            with open(card_path, "rb") as fh:
                jb = fh.read()
            fut = ex.submit(
                call_gemini_audit,
                client,
                model_name,
                jb,
                det_id,
                area_m2,
                etiq,
                solidity,
                rect,
                max_retries,
                exemplars,
                ex_b64_map,
                (cues_by_id or {}).get(det_id),
            )
            fut_map[fut] = det_id

        done = 0
        for fut in as_completed(fut_map):
            det_id = fut_map[fut]
            done += 1
            try:
                rec = fut.result()
                with cache_lock:
                    cached[det_id] = rec
                    total_in_tok += rec["input_tokens"]
                    total_out_tok += rec["output_tokens"]
                    if write_cache:
                        with open(cache_path, "a", encoding="utf-8") as cf:
                            cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if done <= 10 or done % 20 == 0 or done == len(jobs):
                    print(
                        f"  [{done}/{len(jobs)}] ID {det_id}: {rec['vlm_class']} "
                        f"(real={rec['is_real_building']}, conf={rec['confidence']}) | "
                        f"roof='{rec['roof_obs']}' | ctx='{rec['context_obs']}' -> {rec['reason_es']}"
                    )
            except Exception as exc:
                failed.append((det_id, str(exc)))
                print(f"  ERROR ID {det_id}: {exc}")

    return total_in_tok, total_out_tok, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 3 VLM false-positive auditor (local Qwen2.5-VL or Gemini API).")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--aoi", default="el_fraile")
    parser.add_argument("--backend", choices=["local", "gemini"], default=None)
    parser.add_argument("--input-layer", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--run-tag", default=None)
    parser.add_argument("--ids", default="", help="Comma-separated det_id list for targeted smoke testing.")
    parser.add_argument("--rebuild-cards", action="store_true", help="Re-render audit cards even if already on disk.")
    parser.add_argument("--load-in-4bit", action="store_true", help="Load local VLM with bitsandbytes 4-bit NF4 quantization.")
    parser.add_argument("--no-cache", action="store_true", help="Ignore existing cache; skip appending when combined with --ids.")
    parser.add_argument("--no-few-shot", action="store_true", help="Disable few-shot visual exemplar cards.")
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--limit", type=int, default=0, help="If >0, audit only first N detections (smoke test).")
    args = parser.parse_args()

    t0 = time.time()
    cfg = load_config(args.config)
    base_dir = os.path.dirname(os.path.abspath(args.config))
    s2 = cfg["stage2"]
    s3 = cfg["stage3"]
    aoi_cfg = cfg["aois"][args.aoi]

    backend = args.backend or str(s3.get("backend", "local"))
    cog_path = resolve_path(base_dir, str(aoi_cfg["output_cog"]))
    catastro_gpkg = str(s2["catastro_gpkg"])
    in_gpkg = resolve_path(base_dir, str(s3["input_gpkg"]))
    in_layer = args.input_layer or str(s3["input_layer"])
    short_tag = re.sub(r"^sam2_", "", in_layer)
    run_tag = str(args.run_tag if args.run_tag is not None else s3.get("run_tag", "")).strip()
    tag_part = f"{run_tag}_{short_tag}" if run_tag else short_tag
    out_gpkg = resolve_path(base_dir, str(s3["output_gpkg"]))
    out_layer = f"vlm_{backend}_{tag_part}"
    cache_path = resolve_path(base_dir, f"stage3_vlm_cache_{backend}_{tag_part}.jsonl")
    cards_dir = resolve_path(base_dir, str(s3["cards_dir"]))
    if args.model:
        vlm_model = args.model
    elif backend == "local":
        vlm_model = str(s3.get("local_vlm_model", "Qwen/Qwen2.5-VL-3B-Instruct"))
    else:
        vlm_model = str(s3.get("vlm_model", "gemini-3.5-flash-lite"))

    card_mode = str(s3.get("card_mode", "single"))
    panel_px = int(s3.get("panel_px", 448))
    close_pad_m = float(s3.get("close_pad_m", 8.0))
    close_min_m = float(s3.get("close_min_m", 22.0))
    close_max_m = float(s3.get("close_max_m", 48.0))
    context_pad_m = float(s3.get("context_pad_m", 36.0))
    context_min_m = float(s3.get("context_min_m", 84.0))
    context_max_m = float(s3.get("context_max_m", 130.0))
    crop_px = int(s3.get("crop_px", 512))
    pad_m = float(s3.get("pad_m", 18.0))
    max_crop_m = float(s3.get("max_crop_m", 64.0))
    workers = args.workers if args.workers is not None else int(s3.get("workers", 4))
    max_retries = int(s3.get("max_retries", 5))

    print(f"=== Stage 3 VLM Auditor | backend={backend} | model={vlm_model} | cards={card_mode} ===")
    print(f"  Input: {in_gpkg} ({in_layer}) -> Output layer: {out_layer}")
    gdf_all = gpd.read_file(in_gpkg, layer=in_layer)
    gdf = gdf_all
    filter_ids = [int(x.strip()) for x in args.ids.split(",") if x.strip()]
    if filter_ids:
        gdf = gdf[gdf["det_id"].astype(int).isin(filter_ids)].copy()
        id_order = {did: i for i, did in enumerate(filter_ids)}
        gdf["_ord"] = gdf["det_id"].astype(int).map(id_order)
        gdf = gdf.sort_values("_ord").drop(columns=["_ord"])
    if args.limit and args.limit > 0:
        gdf = gdf.head(args.limit).copy()
    print(f"  Detections selected: {len(gdf)}")

    with rasterio.open(cog_path) as src:
        cog_crs = str(src.crs)
        cog_bounds = tuple(src.bounds)
    bld_gdf = gpd.read_file(catastro_gpkg, layer="buildings", bbox=cog_bounds).to_crs(cog_crs)

    load_in_4bit = bool(args.load_in_4bit or s3.get("local_load_in_4bit", False))
    write_cache = not (args.no_cache and bool(filter_ids))
    few_shot_panel_px = int(s3.get("few_shot_panel_px", 336))
    cfg_exemplars = [] if args.no_few_shot else list(s3.get("few_shot_exemplars") or [])
    catastro_overlap_flag_m2 = float(s3.get("catastro_overlap_flag_m2", 50.0))
    pool_drop_min_pct = float(s3.get("pool_drop_min_pct", 12.0))
    pool_drop_min_cc_m2 = float(s3.get("pool_drop_min_cc_m2", 15.0))
    pool_context_buf_m = float(s3.get("pool_context_buf_m", 25.0))
    pool_near_min_cc_m2 = float(s3.get("pool_near_min_cc_m2", 2.5))

    if args.no_cache:
        cached = {}
        if not filter_ids and os.path.exists(cache_path):
            os.remove(cache_path)
        print("  --no-cache enabled: starting fresh without loading cached audits.")
    else:
        cached = load_cache(cache_path)
        print(f"  Cached audits loaded: {len(cached)} from {os.path.basename(cache_path)}")

    card_kwargs = {
        "crop_px": crop_px,
        "pad_m": pad_m,
        "max_crop_m": max_crop_m,
        "card_mode": card_mode,
        "panel_px": panel_px,
        "close_pad_m": close_pad_m,
        "close_min_m": close_min_m,
        "close_max_m": close_max_m,
        "context_pad_m": context_pad_m,
        "context_min_m": context_min_m,
        "context_max_m": context_max_m,
    }
    font = get_font(14 if card_mode == "dual_context" else 15)
    jobs: List[Tuple[int, float, str, float, float, str]] = []
    card_paths: Dict[int, str] = {}
    cues_by_id: Dict[int, Dict[str, float]] = {}
    ov_m2_by_id: Dict[int, float] = {}
    auto_flagged_overlaps = 0
    auto_dropped_pools = 0
    exemplars: List[Dict] = []
    with rasterio.open(cog_path) as src:
        if cfg_exemplars:
            exemplars = prepare_exemplars(
                cfg_exemplars,
                gdf_all,
                src,
                bld_gdf,
                cards_dir,
                card_kwargs,
                font,
                args.rebuild_cards,
                pool_context_buf_m=pool_context_buf_m,
                pool_near_min_cc_m2=pool_near_min_cc_m2,
            )
            print(f"  Few-shot visual exemplars ready: {[e['det_id'] for e in exemplars]}")
        for _, row in gdf.iterrows():
            det_id = int(row["det_id"])
            cp = os.path.join(cards_dir, f"det_{det_id:04d}.jpg")
            card_paths[det_id] = cp
            ov_pct = float(row.get("catastro_overlap_pct") or 0.0)
            ov_m2 = round(float(row["area_m2"]) * ov_pct / 100.0, 2)
            ov_m2_by_id[det_id] = ov_m2
            cues = compute_spectral_cues(src, row.geometry, pool_context_buf_m, pool_near_min_cc_m2)
            cues_by_id[det_id] = cues
            if args.rebuild_cards or not os.path.exists(cp):
                render_audit_card(src, row, bld_gdf, out_path=cp, font=font, **card_kwargs)
            if det_id in cached:
                continue
            if catastro_overlap_flag_m2 > 0 and ov_m2 > catastro_overlap_flag_m2:
                rec = {
                    "det_id": det_id,
                    "roof_obs": f"overlaps existing Catastro building by {ov_m2:.1f} m2 ({ov_pct:.1f}%)",
                    "context_obs": "auto-tagged before VLM to avoid double-counting Stage 0",
                    "vlm_class": "ampliacion_o_solape_catastro",
                    "is_real_building": False,
                    "confidence": 0.98,
                    "reason_es": f"Solape de {ov_m2:.1f} m2 ({ov_pct:.1f}%) con edificacion ya registrada en Catastro (posible ampliacion o sangrado de contorno).",
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "vlm_model": "catastro_overlap_filter",
                }
                cached[det_id] = rec
                auto_flagged_overlaps += 1
                if write_cache:
                    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
                    with open(cache_path, "a", encoding="utf-8") as cf:
                        cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(
                    f"  [AUTO-TAG] ID {det_id}: ampliacion_o_solape_catastro "
                    f"(catastro_overlap_m2={ov_m2:.1f} m2, pct={ov_pct:.1f}%)"
                )
                continue
            if cues["pool_in_pct"] >= pool_drop_min_pct and cues["pool_in_max_cc_m2"] >= pool_drop_min_cc_m2:
                rec = {
                    "det_id": det_id,
                    "roof_obs": f"blue swimming pool water ({cues['pool_in_max_cc_m2']:.1f} m2, {cues['pool_in_pct']:.0f}% of polygon)",
                    "context_obs": "auto-filtered by HSV pool detector before VLM",
                    "vlm_class": "no_edificacion_fp",
                    "is_real_building": False,
                    "confidence": 0.98,
                    "reason_es": "Descartado automaticamente: piscina o lamina de agua azul detectada dentro del poligono (no es edificacion techada).",
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "vlm_model": "hsv_pool_filter",
                }
                cached[det_id] = rec
                auto_dropped_pools += 1
                if write_cache:
                    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
                    with open(cache_path, "a", encoding="utf-8") as cf:
                        cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(
                    f"  [AUTO-FILTER] ID {det_id}: no_edificacion_fp (hsv_pool_filter "
                    f"in={cues['pool_in_pct']:.1f}%, maxCC={cues['pool_in_max_cc_m2']:.1f} m2)"
                )
                continue
            sol = float(row["solidity"]) if "solidity" in row and row["solidity"] is not None else 0.0
            rect = (
                float(row["rectangularity"])
                if "rectangularity" in row and row["rectangularity"] is not None
                else 0.0
            )
            jobs.append((det_id, float(row["area_m2"]), str(row.get("ETIQUETA") or "SR"), sol, rect, cp))

    print(
        f"  Cards to audit via {backend}: {len(jobs)} "
        f"(auto_flagged_overlaps={auto_flagged_overlaps}, auto_filtered_pools={auto_dropped_pools}, "
        f"skipped_cached={len(gdf) - len(jobs) - auto_dropped_pools - auto_flagged_overlaps})"
    )

    total_in_tok = sum(int(v.get("input_tokens", 0)) for v in cached.values())
    total_out_tok = sum(int(v.get("output_tokens", 0)) for v in cached.values())
    failed: List[Tuple[int, str]] = []

    if jobs:
        if backend == "local":
            in_t, out_t, failed = run_local_qwen_audits(
                jobs,
                vlm_model,
                cache_path,
                cached,
                load_in_4bit=load_in_4bit,
                write_cache=write_cache,
                exemplars=exemplars,
                few_shot_panel_px=few_shot_panel_px,
                cues_by_id=cues_by_id,
            )
        else:
            in_t, out_t, failed = run_gemini_audits(
                jobs,
                vlm_model,
                cache_path,
                cached,
                workers,
                max_retries,
                exemplars=exemplars,
                few_shot_panel_px=few_shot_panel_px,
                write_cache=write_cache,
                cues_by_id=cues_by_id,
            )
        total_in_tok += in_t
        total_out_tok += out_t

    gdf["catastro_overlap_m2"] = gdf["det_id"].map(lambda i: ov_m2_by_id.get(int(i), 0.0))
    gdf["pool_in_pct"] = gdf["det_id"].map(lambda i: cues_by_id.get(int(i), {}).get("pool_in_pct", 0.0))
    gdf["pool_in_max_cc_m2"] = gdf["det_id"].map(lambda i: cues_by_id.get(int(i), {}).get("pool_in_max_cc_m2", 0.0))
    gdf["near_pool_25m_m2"] = gdf["det_id"].map(lambda i: cues_by_id.get(int(i), {}).get("near_pool_25m_m2", 0.0))
    gdf["green_roof_pct"] = gdf["det_id"].map(lambda i: cues_by_id.get(int(i), {}).get("green_roof_pct", 0.0))
    gdf["roof_obs"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("roof_obs", ""))
    gdf["context_obs"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("context_obs", ""))
    gdf["vlm_class"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_class", "error"))
    gdf["is_real_building"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("is_real_building", False))
    gdf["vlm_confidence"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("confidence", 0.0))
    gdf["reason_es"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("reason_es", ""))
    gdf["card_path"] = gdf["det_id"].map(lambda i: card_paths.get(int(i), ""))
    gdf["vlm_model"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_model", vlm_model))

    if not filter_ids and args.limit == 0:
        gdf.to_file(out_gpkg, layer=out_layer, driver="GPKG")
    else:
        print(f"  Smoke test mode (--ids/--limit): skipped writing {out_gpkg} to avoid lock conflicts.")

    print(f"\n=== STAGE 3 SUMMARY ({backend}: {out_layer}) ===")
    print(
        f"Runtime: {time.time() - t0:.1f}s | failed={len(failed)} "
        f"| auto_flagged_overlaps={auto_flagged_overlaps} | auto_filtered_pools={auto_dropped_pools}"
    )
    print(f"Tokens: input={total_in_tok} | output={total_out_tok} | total={total_in_tok + total_out_tok}")
    print("By vlm_class:", gdf["vlm_class"].value_counts().to_dict())
    n_real = int(gdf["is_real_building"].sum())
    print(f"Real buildings: {n_real} / {len(gdf)} | Filtered out (FP/non-building): {len(gdf) - n_real}")
    print(f"Output GeoPackage: {out_gpkg} (layer={out_layer})")
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
