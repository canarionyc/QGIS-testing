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
import json
import os
import re
import threading
import time
from typing import Dict, List, Optional, Tuple

import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import box
import yaml


VLM_CLASSES = [
    "vivienda_o_bungalow",
    "almacen_o_nave",
    "piscina_o_estanque",
    "invernadero",
    "patio_o_camino_fp",
    "dudoso",
]

REAL_BUILDING_CLASSES = {"vivienda_o_bungalow", "almacen_o_nave"}

VLM_SCHEMA = {
    "type": "object",
    "properties": {
        "vlm_class": {"type": "string", "enum": VLM_CLASSES},
        "is_real_building": {"type": "boolean"},
        "confidence": {"type": "number"},
        "reason_es": {"type": "string"},
    },
    "required": ["vlm_class", "is_real_building", "confidence", "reason_es"],
}

SYSTEM_PROMPT = (
    "Eres un inspector tecnico de urbanismo en Tenerife (Canarias). "
    "Analiza la ortofoto de alta resolucion (12,5 cm/pixel) centrada en el "
    "contorno MAGENTA (deteccion automatica de posible edificacion no catastrada). "
    "Los contornos ROJOS delgados corresponden a edificios ya registrados en Catastro "
    "(pueden presentar un ligero desfase de 1-2 m).\n\n"
    "Clasifica UNICAMENTE lo que hay DENTRO del contorno MAGENTA en una de estas categorias:\n"
    "- vivienda_o_bungalow: casa, cuarto/anexo habitable, caravana/bungalow fijo o ampliacion de vivienda.\n"
    "- almacen_o_nave: nave agricola, galpon, cobertizo, caseta de aperos o almacen metalico/bloque.\n"
    "- piscina_o_estanque: piscina, alberca, estanque de riego o deposito de agua circular/rectangular.\n"
    "- invernadero: estructura agricola cubierta de plastico, malla sombra o policarbonato.\n"
    "- patio_o_camino_fp: falso positivo (solera vacia, patio hormigonado, camino, aparcamiento, tierra, sombras o arboles).\n"
    "- dudoso: resolucion insuficiente, oclusion por arboles o caso ambiguo.\n\n"
    "Reglas:\n"
    "- is_real_building = true SOLO para vivienda_o_bungalow o almacen_o_nave.\n"
    "- confidence entre 0.0 y 1.0.\n"
    "- reason_es: exactamente 1 frase concisa en espanol describiendo la evidencia visual real "
    "(ej. cubierta, sombras, vehiculos, acopios, desfase con edificio rojo vecino)."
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


def render_audit_card(
    src: rasterio.DatasetReader,
    row,
    bld_gdf: gpd.GeoDataFrame,
    crop_px: int,
    pad_m: float,
    max_crop_m: float,
    out_path: str,
    font,
) -> None:
    cb = src.bounds
    minx, miny, maxx, maxy = row.geometry.bounds
    cx = 0.5 * (minx + maxx)
    cy = 0.5 * (miny + maxy)
    span = min(max(max(maxx - minx, maxy - miny) + 2.0 * pad_m, 34.0), max_crop_m)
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
        (crop_px, crop_px), Image.Resampling.BILINEAR
    )
    draw = ImageDraw.Draw(img)

    def world_to_px(x: float, y: float) -> Tuple[float, float]:
        return ((x - cminx) / max(w_m, 1e-6) * crop_px, (cmaxy - y) / max(h_m, 1e-6) * crop_px)

    nearby = bld_gdf[bld_gdf.geometry.intersects(box(cminx, cminy, cmaxx, cmaxy))]
    for bg in nearby.geometry:
        draw_geom_outline(draw, bg, world_to_px, color=(255, 59, 48), width=2)

    draw_geom_outline(draw, row.geometry, world_to_px, color=(255, 0, 255), width=3)

    etiq = str(row.get("ETIQUETA") or "SR")
    label = f"ID {int(row['det_id'])} | {float(row['area_m2']):.0f} m2 | {etiq}"
    draw.rectangle((0, 0, min(crop_px, 265), 26), fill=(15, 23, 42))
    draw.text((8, 5), label, fill=(255, 255, 255), font=font)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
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
    vcls = str(parsed.get("vlm_class", "dudoso")).strip().lower()
    if vcls not in VLM_CLASSES:
        vcls = "dudoso"
    try:
        conf = float(parsed.get("confidence", 0.5))
    except (TypeError, ValueError):
        conf = 0.5
    conf = max(0.0, min(1.0, conf))
    reason = str(parsed.get("reason_es", "")).strip() or "Sin descripcion."
    return {
        "det_id": det_id,
        "vlm_class": vcls,
        "is_real_building": vcls in REAL_BUILDING_CLASSES,
        "confidence": round(conf, 3),
        "reason_es": reason,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "vlm_model": model_name,
    }


def run_local_qwen_audits(
    jobs: List[Tuple[int, float, str, str]],
    model_name: str,
    cache_path: str,
    cached: Dict[int, Dict],
) -> Tuple[int, int, List[Tuple[int, str]]]:
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    t_load = time.time()
    print(f"  Loading local VLM on CUDA (bf16): {model_name} ...")
    processor = AutoProcessor.from_pretrained(model_name)
    model = AutoModelForImageTextToText.from_pretrained(
        model_name,
        dtype=torch.bfloat16,
        device_map="cuda",
        use_kernels=False,
    )
    model.eval()
    print(f"  Local VLM loaded in {time.time() - t_load:.1f}s")

    total_in_tok = 0
    total_out_tok = 0
    failed: List[Tuple[int, str]] = []
    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)

    json_hint = (
        '\n\nPrimero observa que hay literalmente DENTRO del contorno MAGENTA '
        '(¿agua azul de piscina?, ¿hormigon/tierra vacia?, ¿plastico de invernadero?, '
        '¿nave metalica/almacen?, ¿tejado de casa o edificio plano?).\n'
        'Responde UNICAMENTE con un objeto JSON valido en este orden exacto '
        '(describe primero en reason_es y luego decide vlm_class):\n'
        '{"reason_es": "<una sola frase describiendo exactamente lo visible dentro del borde magenta>", '
        '"vlm_class": "<elige una: patio_o_camino_fp | piscina_o_estanque | invernadero | almacen_o_nave | vivienda_o_bungalow | dudoso>", '
        '"is_real_building": <true o false>, '
        '"confidence": <numero entre 0.0 y 1.0>}'
    )

    with torch.inference_mode():
        for done, (det_id, area_m2, etiq, card_path) in enumerate(jobs, start=1):
            try:
                pil_img = Image.open(card_path).convert("RGB")
                prompt = (
                    f"{SYSTEM_PROMPT}\n\n"
                    f"Metadatos: ID={det_id}, superficie_aprox={area_m2:.1f} m2, zona={etiq}."
                    f"{json_hint}"
                )
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {"type": "image"},
                            {"type": "text", "text": prompt},
                        ],
                    }
                ]
                text = processor.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                inputs = processor(
                    text=[text], images=[pil_img], padding=True, return_tensors="pt"
                ).to("cuda")
                in_len = int(inputs["input_ids"].shape[1])
                out_ids = model.generate(**inputs, max_new_tokens=140, do_sample=False)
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
                with open(cache_path, "a", encoding="utf-8") as cf:
                    cf.write(json.dumps(rec, ensure_ascii=False) + "\n")

                if done <= 5 or done % 15 == 0 or done == len(jobs):
                    print(
                        f"  [{done}/{len(jobs)}] ID {det_id}: {rec['vlm_class']} "
                        f"(real={rec['is_real_building']}, conf={rec['confidence']}) -> {rec['reason_es']}"
                    )
            except Exception as exc:
                failed.append((det_id, str(exc)))
                print(f"  ERROR ID {det_id}: {exc}")

    del model, processor
    gc.collect()
    torch.cuda.empty_cache()
    return total_in_tok, total_out_tok, failed


def call_gemini_audit(
    client,
    model_name: str,
    jpeg_bytes: bytes,
    det_id: int,
    area_m2: float,
    etiq: str,
    max_retries: int,
) -> Dict:
    prompt = f"{SYSTEM_PROMPT}\n\nMetadatos: ID={det_id}, superficie_aprox={area_m2:.1f} m2, zona={etiq}."
    b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
    last_err: Optional[Exception] = None
    for attempt in range(1, max_retries + 1):
        try:
            interaction = client.interactions.create(
                model=model_name,
                store=False,
                input=[
                    {"type": "text", "text": prompt},
                    {"type": "image", "data": b64, "mime_type": "image/jpeg"},
                ],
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
    jobs: List[Tuple[int, float, str, str]],
    model_name: str,
    cache_path: str,
    cached: Dict[int, Dict],
    workers: int,
    max_retries: int,
) -> Tuple[int, int, List[Tuple[int, str]]]:
    from google import genai

    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        raise RuntimeError("Neither GEMINI_API_KEY nor GOOGLE_API_KEY is set in environment.")

    client = genai.Client()
    total_in_tok = 0
    total_out_tok = 0
    failed: List[Tuple[int, str]] = []
    cache_lock = threading.Lock()
    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {}
        for det_id, area_m2, etiq, card_path in jobs:
            with open(card_path, "rb") as fh:
                jb = fh.read()
            fut = ex.submit(call_gemini_audit, client, model_name, jb, det_id, area_m2, etiq, max_retries)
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
                    with open(cache_path, "a", encoding="utf-8") as cf:
                        cf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                if done <= 5 or done % 20 == 0 or done == len(jobs):
                    print(
                        f"  [{done}/{len(jobs)}] ID {det_id}: {rec['vlm_class']} "
                        f"(real={rec['is_real_building']}, conf={rec['confidence']}) -> {rec['reason_es']}"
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
    out_gpkg = resolve_path(base_dir, str(s3["output_gpkg"]))
    out_layer = f"vlm_{backend}_{short_tag}"
    cache_path = resolve_path(base_dir, f"stage3_vlm_cache_{backend}_{short_tag}.jsonl")
    cards_dir = resolve_path(base_dir, str(s3["cards_dir"]))
    if args.model:
        vlm_model = args.model
    elif backend == "local":
        vlm_model = str(s3.get("local_vlm_model", "Qwen/Qwen2.5-VL-3B-Instruct"))
    else:
        vlm_model = str(s3.get("vlm_model", "gemini-3.5-flash-lite"))

    crop_px = int(s3.get("crop_px", 512))
    pad_m = float(s3.get("pad_m", 18.0))
    max_crop_m = float(s3.get("max_crop_m", 64.0))
    workers = args.workers if args.workers is not None else int(s3.get("workers", 4))
    max_retries = int(s3.get("max_retries", 5))

    print(f"=== Stage 3 VLM Auditor | backend={backend} | model={vlm_model} ===")
    print(f"  Input: {in_gpkg} ({in_layer}) -> Output layer: {out_layer}")
    gdf = gpd.read_file(in_gpkg, layer=in_layer)
    if args.limit and args.limit > 0:
        gdf = gdf.head(args.limit).copy()
    print(f"  Detections selected: {len(gdf)}")

    with rasterio.open(cog_path) as src:
        cog_crs = str(src.crs)
        cog_bounds = tuple(src.bounds)
    bld_gdf = gpd.read_file(catastro_gpkg, layer="buildings", bbox=cog_bounds).to_crs(cog_crs)

    cached = load_cache(cache_path)
    print(f"  Cached audits loaded: {len(cached)} from {os.path.basename(cache_path)}")

    font = get_font(15)
    jobs: List[Tuple[int, float, str, str]] = []
    card_paths: Dict[int, str] = {}
    with rasterio.open(cog_path) as src:
        for _, row in gdf.iterrows():
            det_id = int(row["det_id"])
            cp = os.path.join(cards_dir, f"det_{det_id:04d}.jpg")
            card_paths[det_id] = cp
            if det_id in cached:
                continue
            if not os.path.exists(cp):
                render_audit_card(src, row, bld_gdf, crop_px, pad_m, max_crop_m, cp, font)
            jobs.append((det_id, float(row["area_m2"]), str(row.get("ETIQUETA") or "SR"), cp))

    print(f"  Cards to audit via {backend}: {len(jobs)} (skipped cached={len(gdf) - len(jobs)})")

    total_in_tok = sum(int(v.get("input_tokens", 0)) for v in cached.values())
    total_out_tok = sum(int(v.get("output_tokens", 0)) for v in cached.values())
    failed: List[Tuple[int, str]] = []

    if jobs:
        if backend == "local":
            in_t, out_t, failed = run_local_qwen_audits(jobs, vlm_model, cache_path, cached)
        else:
            in_t, out_t, failed = run_gemini_audits(jobs, vlm_model, cache_path, cached, workers, max_retries)
        total_in_tok += in_t
        total_out_tok += out_t

    gdf["vlm_class"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_class", "error"))
    gdf["is_real_building"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("is_real_building", False))
    gdf["vlm_confidence"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("confidence", 0.0))
    gdf["reason_es"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("reason_es", ""))
    gdf["card_path"] = gdf["det_id"].map(lambda i: card_paths.get(int(i), ""))
    gdf["vlm_model"] = gdf["det_id"].map(lambda i: cached.get(int(i), {}).get("vlm_model", vlm_model))

    if args.limit == 0 or len(failed) == 0:
        gdf.to_file(out_gpkg, layer=out_layer, driver="GPKG")

    print(f"\n=== STAGE 3 SUMMARY ({backend}: {out_layer}) ===")
    print(f"Runtime: {time.time() - t0:.1f}s | failed={len(failed)}")
    print(f"Tokens: input={total_in_tok} | output={total_out_tok} | total={total_in_tok + total_out_tok}")
    print("By vlm_class:", gdf["vlm_class"].value_counts().to_dict())
    n_real = int(gdf["is_real_building"].sum())
    print(f"Real buildings: {n_real} / {len(gdf)} | Filtered out (FP/non-building): {len(gdf) - n_real}")
    print(f"Output GeoPackage: {out_gpkg} (layer={out_layer})")
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
