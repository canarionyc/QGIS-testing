"""Stage 2 CV: Self-bootstrapped DINO + SAM 2.1 unmapped building detector.

Runs on the local NVIDIA RTX 5070 (CUDA bf16) using system Python 3.12:
  1. Loads El Fraile local COG (EPSG:4083), SIPU CLA.shp (SR*), and Catastro INSPIRE.
  2. Extracts dense frozen DINOv2 (or DINOv3) patch features on a sliding window.
  3. Trains a 2-round Positive-Unlabeled (PU) logistic probe directly from known
     Catastro non-agricultural roofs vs. clean rural/greenhouse background patches.
  4. Thresholds high-probability roof blobs inside Suelo Rustico outside buffered
     Catastro footprints.
  5. Prompts SAM 2.1 (facebook/sam2.1-hiera-large) on native 12.5 cm/px crops to
     produce crisp building polygons, filters overlaps with Catastro, joins zoning
     and parcel attributes, and writes Stage2_Unmapped_Detections.gpkg.
"""

from __future__ import annotations

import argparse
import gc
import math
import os
import time
from typing import Dict, List, Optional, Tuple

import cv2
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from shapely.geometry import box, shape
from shapely.ops import unary_union
from shapely.validation import make_valid
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
import torch
from transformers import AutoImageProcessor, AutoModel, Sam2Model, Sam2Processor
import yaml


def load_config(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def resolve_path(base_dir: str, p: str) -> str:
    return p if os.path.isabs(p) else os.path.join(base_dir, p)


def compute_patch_grid(
    cog_bounds: rasterio.coords.BoundingBox,
    dino_gsd_m: float,
    patch_size: int,
) -> Tuple[int, int, int, int, rasterio.Affine, rasterio.Affine, float]:
    """Compute downsampled raster dimensions and patch-grid transform."""
    width_m = cog_bounds.right - cog_bounds.left
    height_m = cog_bounds.top - cog_bounds.bottom
    img_w = int(round(width_m / dino_gsd_m))
    img_h = int(round(height_m / dino_gsd_m))
    # Ensure exact multiple of patch_size for clean tiling
    img_w = int(math.ceil(img_w / patch_size) * patch_size)
    img_h = int(math.ceil(img_h / patch_size) * patch_size)
    hp = img_h // patch_size
    wp = img_w // patch_size
    patch_m = dino_gsd_m * patch_size
    tf_img = from_origin(cog_bounds.left, cog_bounds.top, dino_gsd_m, dino_gsd_m)
    tf_patch = from_origin(cog_bounds.left, cog_bounds.top, patch_m, patch_m)
    return img_w, img_h, wp, hp, tf_img, tf_patch, patch_m


def make_sliding_starts(full_len: int, win_len: int, stride: int) -> List[int]:
    if full_len <= win_len:
        return [0]
    starts = list(range(0, full_len - win_len + 1, stride))
    if starts[-1] != full_len - win_len:
        starts.append(full_len - win_len)
    return starts


def extract_dino_embeddings(
    img_rgb: np.ndarray,
    model_id: str,
    win_px_req: int,
    stride_px_req: int,
    batch_size: int,
    device: str,
) -> Tuple[np.ndarray, int, float]:
    """Extract L2-normalized dense patch embeddings [H_p, W_p, D] using frozen DINO."""
    t0 = time.time()
    print(f"\n[Phase 2] Loading DINO model: {model_id} ...")
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModel.from_pretrained(model_id, torch_dtype=torch.bfloat16).to(device)
    model.eval()

    cfg = model.config
    patch_size = int(getattr(cfg, "patch_size", 14))
    num_reg = int(getattr(cfg, "num_register_tokens", 0))
    n_prefix = 1 + num_reg  # CLS + register tokens

    win_px = max(patch_size * 8, int(round(win_px_req / patch_size) * patch_size))
    stride_px = max(patch_size * 4, int(round(stride_px_req / patch_size) * patch_size))
    p_win = win_px // patch_size

    img_h, img_w, _ = img_rgb.shape
    hp = img_h // patch_size
    wp = img_w // patch_size

    # Pad bottom/right if smaller than window
    pad_h = max(0, win_px - img_h)
    pad_w = max(0, win_px - img_w)
    if pad_h > 0 or pad_w > 0:
        img_work = np.pad(img_rgb, ((0, pad_h), (0, pad_w), (0, 0)), mode="reflect")
    else:
        img_work = img_rgb

    ys = make_sliding_starts(img_work.shape[0], win_px, stride_px)
    xs = make_sliding_starts(img_work.shape[1], win_px, stride_px)
    coords = [(y, x) for y in ys for x in xs]
    print(f"  patch_size={patch_size} | n_prefix={n_prefix} | win_px={win_px} | stride={stride_px} | windows={len(coords)}")

    # Compute mean/std normalization from processor
    mean = np.array(getattr(processor, "image_mean", [0.485, 0.456, 0.406]), dtype=np.float32)
    std = np.array(getattr(processor, "image_std", [0.229, 0.224, 0.225]), dtype=np.float32)

    hidden_size = int(cfg.hidden_size)
    feat_sum = np.zeros((hp, wp, hidden_size), dtype=np.float32)
    feat_cnt = np.zeros((hp, wp), dtype=np.float32)

    # Slight center weighting reduces seam artifacts on window borders
    wy = np.hanning(p_win + 2)[1:-1].astype(np.float32)
    wx = np.hanning(p_win + 2)[1:-1].astype(np.float32)
    w_patch = np.outer(wy, wx)
    w_patch = np.clip(w_patch, 0.15, 1.0)

    with torch.inference_mode():
        for i in range(0, len(coords), batch_size):
            batch_coords = coords[i : i + batch_size]
            crops = []
            for y0, x0 in batch_coords:
                c = img_work[y0 : y0 + win_px, x0 : x0 + win_px].astype(np.float32) / 255.0
                c = (c - mean) / std
                crops.append(c.transpose(2, 0, 1))
            pixel_values = torch.from_numpy(np.stack(crops, axis=0)).to(device, dtype=torch.bfloat16)

            out = model(pixel_values=pixel_values)
            tokens = out.last_hidden_state[:, n_prefix:, :]  # [B, p_win*p_win, D]
            expected_tokens = p_win * p_win
            if tokens.shape[1] != expected_tokens:
                raise RuntimeError(
                    f"Unexpected patch token count: got {tokens.shape[1]}, expected {expected_tokens} "
                    f"(last_hidden_state={tuple(out.last_hidden_state.shape)}, n_prefix={n_prefix})"
                )
            patches = tokens.float().cpu().numpy().reshape(len(batch_coords), p_win, p_win, hidden_size)

            for b_idx, (y0, x0) in enumerate(batch_coords):
                py0 = y0 // patch_size
                px0 = x0 // patch_size
                py1 = min(hp, py0 + p_win)
                px1 = min(wp, px0 + p_win)
                sh = py1 - py0
                sw = px1 - px0
                wt = w_patch[:sh, :sw, None]
                feat_sum[py0:py1, px0:px1] += patches[b_idx, :sh, :sw] * wt
                feat_cnt[py0:py1, px0:px1] += w_patch[:sh, :sw]

            if (i // batch_size) % 25 == 0 or (i + batch_size) >= len(coords):
                print(f"  DINO windows: {min(i + batch_size, len(coords))}/{len(coords)}")

    del model, processor
    gc.collect()
    torch.cuda.empty_cache()

    feat = feat_sum / np.maximum(feat_cnt[:, :, None], 1e-6)
    norms = np.linalg.norm(feat, axis=-1, keepdims=True)
    feat = (feat / np.maximum(norms, 1e-6)).astype(np.float16)
    elapsed = time.time() - t0
    print(f"  Dense embeddings ready: {feat.shape} in {elapsed:.1f}s")
    return feat, patch_size, elapsed


def train_pu_probe(
    feats: np.ndarray,
    pos_mask: np.ndarray,
    neg_pool_mask: np.ndarray,
    pu_neg_thresh: float,
    seed: int = 42,
) -> Tuple[np.ndarray, Dict[str, float]]:
    """2-round Positive-Unlabeled logistic probe on frozen DINO patch embeddings."""
    rng = np.random.default_rng(seed)
    hp, wp, dim = feats.shape
    flat = feats.reshape(-1, dim).astype(np.float32)

    pos_idx = np.flatnonzero(pos_mask.ravel())
    neg_idx = np.flatnonzero(neg_pool_mask.ravel())
    if len(pos_idx) < 20:
        raise RuntimeError(f"Too few positive roof patches found ({len(pos_idx)}).")

    pos_sample = rng.choice(pos_idx, size=min(len(pos_idx), 6000), replace=False)
    neg_sample_r1 = rng.choice(neg_idx, size=min(len(neg_idx), 18000), replace=False)
    print(f"\n[Phase 3] PU Linear Probe | pos_total={len(pos_idx)} (used={len(pos_sample)}) | neg_pool={len(neg_idx)} (r1={len(neg_sample_r1)})")

    # Round 1
    x_r1 = np.concatenate([flat[pos_sample], flat[neg_sample_r1]], axis=0)
    y_r1 = np.concatenate([np.ones(len(pos_sample)), np.zeros(len(neg_sample_r1))]).astype(np.int32)
    clf_r1 = LogisticRegression(C=0.5, class_weight="balanced", max_iter=500)
    clf_r1.fit(x_r1, y_r1)
    p_r1 = clf_r1.predict_proba(flat)[:, 1]

    # Round 2: purge potential unmapped roofs from negative pool
    clean_neg_mask = neg_pool_mask.ravel() & (p_r1 < pu_neg_thresh)
    clean_neg_idx = np.flatnonzero(clean_neg_mask)
    if len(clean_neg_idx) < 500:
        clean_neg_idx = neg_idx
    neg_sample_r2 = rng.choice(clean_neg_idx, size=min(len(clean_neg_idx), 18000), replace=False)
    purged = len(neg_idx) - len(clean_neg_idx)
    print(f"  PU Round 2 purged {purged} roof-like patches from negatives (clean={len(clean_neg_idx)}, used={len(neg_sample_r2)})")

    x_r2 = np.concatenate([flat[pos_sample], flat[neg_sample_r2]], axis=0)
    y_r2 = np.concatenate([np.ones(len(pos_sample)), np.zeros(len(neg_sample_r2))]).astype(np.int32)

    # 5-fold CV metrics on Round 2 dataset
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    oof = np.zeros(len(y_r2), dtype=np.float32)
    for tr, va in skf.split(x_r2, y_r2):
        c = LogisticRegression(C=0.5, class_weight="balanced", max_iter=500)
        c.fit(x_r2[tr], y_r2[tr])
        oof[va] = c.predict_proba(x_r2[va])[:, 1]
    auc = float(roc_auc_score(y_r2, oof))
    pred = (oof >= 0.5).astype(np.int32)
    prec = float(precision_score(y_r2, pred, zero_division=0))
    rec = float(recall_score(y_r2, pred, zero_division=0))
    print(f"  5-fold CV | ROC-AUC={auc:.4f} | Precision={prec:.4f} | Recall={rec:.4f}")

    clf_r2 = LogisticRegression(C=0.5, class_weight="balanced", max_iter=500)
    clf_r2.fit(x_r2, y_r2)
    prob_map = clf_r2.predict_proba(flat)[:, 1].reshape(hp, wp).astype(np.float32)
    return prob_map, {"auc": auc, "precision": prec, "recall": rec, "purged_neg": purged}


def save_prob_tif(prob_map: np.ndarray, out_tif: str, tf_patch: rasterio.Affine, crs: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_tif)), exist_ok=True)
    with rasterio.open(
        out_tif,
        "w",
        driver="GTiff",
        height=prob_map.shape[0],
        width=prob_map.shape[1],
        count=1,
        dtype="float32",
        crs=crs,
        transform=tf_patch,
        compress="DEFLATE",
        tiled=True,
    ) as dst:
        dst.write(prob_map, 1)


def extract_candidate_blobs(
    prob_map: np.ndarray,
    sr_mask: np.ndarray,
    cat_excl_mask: np.ndarray,
    tf_patch: rasterio.Affine,
    patch_m: float,
    prob_threshold: float,
    min_area_m2: float,
    dense_cluster_thresh_m2: float,
    crs: str,
) -> Tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Extract DINO candidate blobs and preserve large dense clusters via peak splitting.

    Returns:
      - blobs_gdf: all connected components >= min_area_m2 (with is_dense_cluster flag)
      - seeds_gdf: SAM 2.1 prompt seeds (1 per normal blob; local-maxima seeds inside dense clusters)
    """
    cand_mask = (prob_map >= prob_threshold) & sr_mask & (~cat_excl_mask)
    num_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(cand_mask.astype(np.uint8), connectivity=8)

    patch_area = patch_m * patch_m
    blobs: List[Dict] = []
    seeds: List[Dict] = []

    # 5x5 dilation on 3.5 m/patch grid enforces ~14-17 m peak spacing inside dense clusters
    dil_kernel = np.ones((5, 5), dtype=np.uint8)
    prob_dil = cv2.dilate(prob_map.astype(np.float32), dil_kernel)
    is_local_max = (prob_map >= prob_dil - 1e-6) & cand_mask

    for lbl in range(1, num_lbl):
        area_px = int(stats[lbl, cv2.CC_STAT_AREA])
        area_m2 = area_px * patch_area
        if area_m2 < min_area_m2:
            continue
        x0 = int(stats[lbl, cv2.CC_STAT_LEFT])
        y0 = int(stats[lbl, cv2.CC_STAT_TOP])
        bw = int(stats[lbl, cv2.CC_STAT_WIDTH])
        bh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
        sub_lbl = (labels[y0 : y0 + bh, x0 : x0 + bw] == lbl)
        sub_prob_vals = prob_map[y0 : y0 + bh, x0 : x0 + bw][sub_lbl]
        p_max = float(sub_prob_vals.max())
        p_mean = float(sub_prob_vals.mean())

        sub_p_full = np.where(sub_lbl, prob_map[y0 : y0 + bh, x0 : x0 + bw], -1.0)
        py_loc, px_loc = np.unravel_index(int(np.argmax(sub_p_full)), sub_p_full.shape)
        peak_x, peak_y = rasterio.transform.xy(tf_patch, y0 + py_loc, x0 + px_loc, offset="center")

        sub_tf = tf_patch * rasterio.Affine.translation(x0, y0)
        geoms = [shape(g) for g, v in shapes(sub_lbl.astype(np.uint8), mask=sub_lbl, transform=sub_tf) if v == 1]
        if not geoms:
            continue
        geom = make_valid(unary_union(geoms))
        is_dense = 1 if area_m2 > dense_cluster_thresh_m2 else 0
        blob_id = len(blobs) + 1
        blobs.append({
            "blob_id": blob_id,
            "dino_area_m2": round(float(geom.area), 2),
            "dino_prob_max": round(p_max, 4),
            "dino_prob_mean": round(p_mean, 4),
            "is_dense_cluster": is_dense,
            "peak_x": float(peak_x),
            "peak_y": float(peak_y),
            "geometry": geom,
        })

        if is_dense == 0:
            seeds.append({
                "blob_id": blob_id,
                "dino_area_m2": round(float(geom.area), 2),
                "dino_prob_max": round(p_max, 4),
                "dino_prob_mean": round(p_mean, 4),
                "from_dense_cluster": 0,
                "peak_x": float(peak_x),
                "peak_y": float(peak_y),
                "geometry": geom,
            })
        else:
            # Subdivide dense cluster into local-maxima prompts so SAM 2.1 catches individual structures
            sub_peaks = is_local_max[y0 : y0 + bh, x0 : x0 + bw] & sub_lbl
            pys, pxs = np.nonzero(sub_peaks)
            if len(pys) == 0:
                pys, pxs = np.array([py_loc]), np.array([px_loc])
            # Cap at top 80 peaks per cluster by probability to keep runtime crisp
            peak_probs = prob_map[y0 + pys, x0 + pxs]
            order = np.argsort(-peak_probs)[:80]
            half_box = max(patch_m * 2.2, 8.0)
            for oi in order:
                wx, wy = rasterio.transform.xy(tf_patch, int(y0 + pys[oi]), int(x0 + pxs[oi]), offset="center")
                p_box = box(wx - half_box, wy - half_box, wx + half_box, wy + half_box)
                seeds.append({
                    "blob_id": blob_id,
                    "dino_area_m2": round(float(geom.area), 2),
                    "dino_prob_max": round(float(peak_probs[oi]), 4),
                    "dino_prob_mean": round(p_mean, 4),
                    "from_dense_cluster": 1,
                    "peak_x": float(wx),
                    "peak_y": float(wy),
                    "geometry": p_box,
                })

    blob_cols = ["blob_id", "dino_area_m2", "dino_prob_max", "dino_prob_mean", "is_dense_cluster", "peak_x", "peak_y", "geometry"]
    seed_cols = ["blob_id", "dino_area_m2", "dino_prob_max", "dino_prob_mean", "from_dense_cluster", "peak_x", "peak_y", "geometry"]
    blobs_gdf = gpd.GeoDataFrame(blobs, crs=crs) if blobs else gpd.GeoDataFrame(columns=blob_cols, crs=crs)
    seeds_gdf = gpd.GeoDataFrame(seeds, crs=crs) if seeds else gpd.GeoDataFrame(columns=seed_cols, crs=crs)
    n_dense = int((blobs_gdf["is_dense_cluster"] == 1).sum()) if len(blobs_gdf) else 0
    print(f"\n[Phase 4a] Blobs={len(blobs_gdf)} (dense_clusters={n_dense} > {dense_cluster_thresh_m2:.0f} m2) | SAM2 seeds={len(seeds_gdf)} (thresh={prob_threshold})")
    return blobs_gdf, seeds_gdf


def refine_with_sam2(
    cog_path: str,
    blobs_gdf: gpd.GeoDataFrame,
    sam2_model_id: str,
    pad_m: float,
    max_crop_m: float,
    min_area_m2: float,
    max_area_m2: float,
    min_sam2_iou: float,
    min_solidity: float,
    min_rectangularity: float,
    device: str,
) -> gpd.GeoDataFrame:
    empty_cols = [
        "det_id", "blob_id", "area_m2", "dino_prob_max", "dino_prob_mean",
        "sam2_iou", "solidity", "rectangularity", "geometry",
    ]
    if len(blobs_gdf) == 0:
        return gpd.GeoDataFrame(columns=empty_cols, crs=blobs_gdf.crs)

    t0 = time.time()
    print(f"\n[Phase 4b] Loading SAM 2.1 model: {sam2_model_id} ...")
    processor = Sam2Processor.from_pretrained(sam2_model_id)
    model = Sam2Model.from_pretrained(sam2_model_id, torch_dtype=torch.bfloat16).to(device)
    model.eval()

    detections = []
    with rasterio.open(cog_path) as src:
        cb = src.bounds
        with torch.inference_mode():
            for idx, row in blobs_gdf.iterrows():
                minx, miny, maxx, maxy = row.geometry.bounds
                bw = maxx - minx
                bh = maxy - miny
                # Skip very large blobs directly or cap crop around peak
                if max(bw, bh) > max_crop_m:
                    half = max_crop_m * 0.5
                    cminx = max(cb.left, row["peak_x"] - half)
                    cmaxx = min(cb.right, row["peak_x"] + half)
                    cminy = max(cb.bottom, row["peak_y"] - half)
                    cmaxy = min(cb.top, row["peak_y"] + half)
                else:
                    cminx = max(cb.left, minx - pad_m)
                    cmaxx = min(cb.right, maxx + pad_m)
                    cminy = max(cb.bottom, miny - pad_m)
                    cmaxy = min(cb.top, maxy + pad_m)

                # Ensure minimum crop size of ~24m for good SAM context
                cx = 0.5 * (cminx + cmaxx)
                cy = 0.5 * (cminy + cmaxy)
                if (cmaxx - cminx) < 24.0:
                    cminx = max(cb.left, cx - 12.0)
                    cmaxx = min(cb.right, cx + 12.0)
                if (cmaxy - cminy) < 24.0:
                    cminy = max(cb.bottom, cy - 12.0)
                    cmaxy = min(cb.top, cy + 12.0)

                win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform)
                win = win.round_offsets().round_lengths()
                crop_tf = src.window_transform(win)
                rgb = src.read([1, 2, 3], window=win)  # [3, H, W]
                if rgb.shape[1] < 16 or rgb.shape[2] < 16:
                    continue
                crop_img = np.transpose(rgb, (1, 2, 0))  # [H, W, 3]
                ch, cw, _ = crop_img.shape

                # World -> crop pixel prompt box & peak point
                inv_tf = ~crop_tf
                px0, py0 = inv_tf * (max(cminx, minx - 1.5), min(cmaxy, maxy + 1.5))
                px1, py1 = inv_tf * (min(cmaxx, maxx + 1.5), max(cminy, miny - 1.5))
                bx0 = float(np.clip(min(px0, px1), 0, cw - 1))
                by0 = float(np.clip(min(py0, py1), 0, ch - 1))
                bx1 = float(np.clip(max(px0, px1), bx0 + 1, cw))
                by1 = float(np.clip(max(py0, py1), by0 + 1, ch))

                pt_x, pt_y = inv_tf * (row["peak_x"], row["peak_y"])
                pt_x = float(np.clip(pt_x, 0, cw - 1))
                pt_y = float(np.clip(pt_y, 0, ch - 1))

                inputs = processor(
                    images=crop_img,
                    input_boxes=[[[bx0, by0, bx1, by1]]],
                    input_points=[[[[pt_x, pt_y]]]],
                    input_labels=[[[1]]],
                    return_tensors="pt",
                )
                pixel_values = inputs["pixel_values"].to(device, dtype=torch.bfloat16)
                input_boxes = inputs["input_boxes"].to(device)
                input_points = inputs["input_points"].to(device)
                input_labels = inputs["input_labels"].to(device)

                outputs = model(
                    pixel_values=pixel_values,
                    input_boxes=input_boxes,
                    input_points=input_points,
                    input_labels=input_labels,
                    multimask_output=True,
                )

                masks_list = processor.post_process_masks(
                    outputs.pred_masks.cpu(),
                    inputs["original_sizes"],
                )
                # masks_list[0]: [num_objs=1, num_masks=3, H, W]
                cand_masks = masks_list[0][0].numpy()
                iou_scores = outputs.iou_scores[0, 0].float().cpu().numpy()

                # Pick highest-IoU mask satisfying area, IoU, and building-shape filters
                order = np.argsort(-iou_scores)
                chosen_geom = None
                chosen_iou = 0.0
                chosen_sol = 0.0
                chosen_rect = 0.0
                for mi in order:
                    iou_val = float(iou_scores[mi])
                    if iou_val < min_sam2_iou:
                        continue
                    m = (cand_masks[mi] > 0).astype(np.uint8)
                    if m.sum() == 0:
                        continue
                    geoms = [shape(g) for g, v in shapes(m, mask=m.astype(bool), transform=crop_tf) if v == 1]
                    if not geoms:
                        continue
                    poly = make_valid(unary_union(geoms)).simplify(0.25, preserve_topology=True)
                    poly = make_valid(poly)
                    if not (min_area_m2 <= poly.area <= max_area_m2):
                        continue
                    hull_area = max(poly.convex_hull.area, 1e-6)
                    mrr_area = max(poly.minimum_rotated_rectangle.area, 1e-6)
                    sol = float(poly.area / hull_area)
                    rect = float(poly.area / mrr_area)
                    if sol < min_solidity or rect < min_rectangularity:
                        continue
                    chosen_geom = poly
                    chosen_iou = iou_val
                    chosen_sol = sol
                    chosen_rect = rect
                    break

                if chosen_geom is None:
                    continue

                detections.append({
                    "det_id": len(detections) + 1,
                    "blob_id": int(row["blob_id"]),
                    "from_dense_cluster": int(row.get("from_dense_cluster", 0)),
                    "area_m2": round(float(chosen_geom.area), 2),
                    "dino_prob_max": float(row["dino_prob_max"]),
                    "dino_prob_mean": float(row["dino_prob_mean"]),
                    "sam2_iou": round(chosen_iou, 4),
                    "solidity": round(chosen_sol, 3),
                    "rectangularity": round(chosen_rect, 3),
                    "geometry": chosen_geom,
                })

                if (len(detections) % 50 == 0) or (idx + 1 == len(blobs_gdf)):
                    print(f"  SAM 2.1 progress: blob {idx + 1}/{len(blobs_gdf)} | kept={len(detections)}")

    del model, processor
    gc.collect()
    torch.cuda.empty_cache()

    print(f"  SAM 2.1 refinement finished in {time.time() - t0:.1f}s | kept={len(detections)}")
    if not detections:
        return gpd.GeoDataFrame(columns=empty_cols, crs=blobs_gdf.crs)
    return gpd.GeoDataFrame(detections, crs=blobs_gdf.crs)


def deduplicate_polygons(gdf: gpd.GeoDataFrame, iou_thresh: float = 0.40) -> gpd.GeoDataFrame:
    if len(gdf) <= 1:
        return gdf.reset_index(drop=True)
    gdf = gdf.sort_values("dino_prob_max", ascending=False).reset_index(drop=True)
    kept_idx: List[int] = []
    sindex = gdf.sindex
    suppressed = set()
    for i in range(len(gdf)):
        if i in suppressed:
            continue
        kept_idx.append(i)
        gi = gdf.geometry.iloc[i]
        for j in sindex.intersection(gi.bounds):
            if j <= i or j in suppressed:
                continue
            gj = gdf.geometry.iloc[j]
            if not gi.intersects(gj):
                continue
            inter = gi.intersection(gj).area
            union = gi.union(gj).area
            if union > 0 and (inter / union) >= iou_thresh:
                suppressed.add(j)
    return gdf.iloc[kept_idx].reset_index(drop=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 2 CV: DINO + SAM 2.1 unmapped rural building detector.")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--aoi", default="el_fraile")
    parser.add_argument("--dino-model", default=None)
    parser.add_argument("--sam2-model", default=None)
    parser.add_argument("--prob-threshold", type=float, default=None)
    parser.add_argument("--min-sam2-iou", type=float, default=None)
    parser.add_argument("--min-solidity", type=float, default=None)
    parser.add_argument("--min-rectangularity", type=float, default=None)
    parser.add_argument("--min-area", type=float, default=None)
    parser.add_argument("--max-area", type=float, default=None)
    parser.add_argument("--run-tag", default=None, help="Layer suffix so multiple thresholds coexist in one GeoPackage.")
    parser.add_argument("--reuse-prob-tif", action="store_true", help="Reuse existing RoofProb GeoTIFF to skip Phases 2-3.")
    parser.add_argument("--skip-sam2", action="store_true")
    args = parser.parse_args()

    t_start = time.time()
    cfg = load_config(args.config)
    base_dir = os.path.dirname(os.path.abspath(args.config))
    s2 = dict(cfg["stage2"])
    aoi_cfg = cfg["aois"][args.aoi]

    cog_path = resolve_path(base_dir, str(aoi_cfg["output_cog"]))
    cla_shp = str(s2["cla_shp"])
    catastro_gpkg = str(s2["catastro_gpkg"])
    out_gpkg = resolve_path(base_dir, str(s2["output_gpkg"]))
    out_prob_tif = resolve_path(base_dir, str(s2["output_prob_tif"]))

    dino_model_id = args.dino_model or str(s2["dino_model_id"])
    sam2_model_id = args.sam2_model or str(s2["sam2_model_id"])
    dino_gsd_m = float(s2.get("dino_gsd_m", 0.25))
    dino_win_px = int(s2.get("dino_win_px", 518))
    dino_stride_px = int(s2.get("dino_stride_px", 448))
    dino_batch_size = int(s2.get("dino_batch_size", 8))
    pos_erode_m = float(s2.get("pos_erode_m", 1.0))
    neg_dilate_m = float(s2.get("neg_dilate_m", 10.0))
    pu_neg_thresh = float(s2.get("pu_neg_thresh", 0.30))
    cat_excl_buf = float(s2.get("catastro_exclude_buffer_m", 2.5))
    prob_threshold = args.prob_threshold if args.prob_threshold is not None else float(s2.get("prob_threshold", 0.90))
    min_area_m2 = args.min_area if args.min_area is not None else float(s2.get("min_area_m2", 20.0))
    max_area_m2 = args.max_area if args.max_area is not None else float(s2.get("max_area_m2", 800.0))
    min_sam2_iou = args.min_sam2_iou if args.min_sam2_iou is not None else float(s2.get("min_sam2_iou", 0.72))
    min_solidity = args.min_solidity if args.min_solidity is not None else float(s2.get("min_solidity", 0.68))
    min_rectangularity = args.min_rectangularity if args.min_rectangularity is not None else float(s2.get("min_rectangularity", 0.52))
    run_tag = args.run_tag or f"p{int(round(prob_threshold*100))}_iou{int(round(min_sam2_iou*100))}_sol{int(round(min_solidity*100))}"
    blob_layer = f"dino_blobs_{run_tag}"
    sam2_layer = f"sam2_{run_tag}"
    max_cat_ov_pct = float(s2.get("max_catastro_overlap_pct", 30.0))
    sam2_pad_m = float(s2.get("sam2_pad_m", 6.0))
    sam2_max_crop_m = float(s2.get("sam2_max_crop_m", 96.0))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"=== Stage 2 CV Pipeline | device={device} | AOI={args.aoi} | tag={run_tag} ===")
    print(f"  COG: {cog_path}")
    print(f"  DINO: {dino_model_id}")
    print(f"  SAM 2.1: {sam2_model_id} (skip={args.skip_sam2})")
    print(f"  Filters: prob>={prob_threshold} | area={min_area_m2}..{max_area_m2} m2 | iou>={min_sam2_iou} | sol>={min_solidity} | rect>={min_rectangularity}")
    print(f"  Layers: {blob_layer}, {sam2_layer}")

    reuse_prob = bool(args.reuse_prob_tif and os.path.exists(out_prob_tif))
    print("\n[Phase 1] Loading COG, CLA.shp, and Catastro INSPIRE ...")
    with rasterio.open(cog_path) as src:
        cog_bounds = src.bounds
        cog_crs = str(src.crs)

    if reuse_prob:
        with rasterio.open(out_prob_tif) as psrc:
            prob_map = psrc.read(1).astype(np.float32)
            tf_patch = psrc.transform
            hp, wp = prob_map.shape
            patch_m = abs(float(tf_patch.a))
        img_rgb = None
        print(f"  Reusing existing RoofProb TIF: {out_prob_tif} ({wp}x{hp}, {patch_m:.2f} m/patch)")
    else:
        from transformers import AutoConfig
        dino_cfg = AutoConfig.from_pretrained(dino_model_id)
        patch_size = int(getattr(dino_cfg, "patch_size", 14))
        with rasterio.open(cog_path) as src:
            img_w, img_h, wp, hp, _, tf_patch, patch_m = compute_patch_grid(cog_bounds, dino_gsd_m, patch_size)
            rgb = src.read([1, 2, 3], out_shape=(3, img_h, img_w), resampling=Resampling.bilinear)
            img_rgb = np.transpose(rgb, (1, 2, 0))
        print(f"  Downsampled image: {img_w}x{img_h} px (~{dino_gsd_m} m/px) -> patch grid {wp}x{hp} ({patch_m:.2f} m/patch)")

    aoi_box = box(cog_bounds.left, cog_bounds.bottom, cog_bounds.right, cog_bounds.top)
    cla_gdf = gpd.read_file(cla_shp).to_crs(cog_crs)
    sr_gdf = cla_gdf[cla_gdf["ETIQUETA"].fillna("").str.startswith("SR")].copy()
    sr_gdf = sr_gdf[sr_gdf.geometry.intersects(aoi_box)].copy()

    bld_gdf = gpd.read_file(catastro_gpkg, layer="buildings", bbox=tuple(cog_bounds)).to_crs(cog_crs)
    parc_gdf = gpd.read_file(catastro_gpkg, layer="cadastral_parcels", bbox=tuple(cog_bounds)).to_crs(cog_crs)
    print(f"  Loaded SR zones={len(sr_gdf)}, Catastro buildings={len(bld_gdf)}, parcels={len(parc_gdf)}")

    # Rasterize masks onto patch grid
    sr_mask = rasterize(
        [(g, 1) for g in sr_gdf.geometry if g is not None and not g.is_empty],
        out_shape=(hp, wp),
        transform=tf_patch,
        fill=0,
        dtype=np.uint8,
    ).astype(bool)

    non_agri = bld_gdf[bld_gdf["currentUse"].fillna("") != "2_agriculture"].copy()
    pos_geoms = []
    for g in non_agri.geometry:
        if g is None or g.is_empty:
            continue
        ge = g.buffer(-pos_erode_m)
        if not ge.is_empty and ge.area >= 4.0:
            pos_geoms.append((ge, 1))
        elif g.area >= 20.0:
            pos_geoms.append((g, 1))
    pos_mask = rasterize(
        pos_geoms,
        out_shape=(hp, wp),
        transform=tf_patch,
        fill=0,
        dtype=np.uint8,
    ).astype(bool)

    bld_dil = [g.buffer(neg_dilate_m) for g in bld_gdf.geometry if g is not None and not g.is_empty]
    dil_mask = rasterize(
        [(g, 1) for g in bld_dil],
        out_shape=(hp, wp),
        transform=tf_patch,
        fill=0,
        dtype=np.uint8,
    ).astype(bool)
    neg_pool_mask = ~dil_mask

    bld_excl = [g.buffer(cat_excl_buf) for g in bld_gdf.geometry if g is not None and not g.is_empty]
    cat_excl_mask = rasterize(
        [(g, 1) for g in bld_excl],
        out_shape=(hp, wp),
        transform=tf_patch,
        fill=0,
        dtype=np.uint8,
    ).astype(bool)

    # [Phase 2 & 3] DINO dense patch embeddings + PU linear probe (skipped if reusing TIF)
    if reuse_prob:
        metrics = None
        print("\n[Phase 2-3] Skipped (--reuse-prob-tif)")
    else:
        feats, _, _ = extract_dino_embeddings(
            img_rgb=img_rgb,
            model_id=dino_model_id,
            win_px_req=dino_win_px,
            stride_px_req=dino_stride_px,
            batch_size=dino_batch_size,
            device=device,
        )
        prob_map, metrics = train_pu_probe(feats, pos_mask, neg_pool_mask, pu_neg_thresh=pu_neg_thresh)
        save_prob_tif(prob_map, out_prob_tif, tf_patch, cog_crs)
        print(f"  Saved probability heatmap: {out_prob_tif}")

    # [Phase 4a] Extract unmapped candidate blobs + dense-cluster seeds (non-destructive GPKG layers)
    blobs_gdf, seeds_gdf = extract_candidate_blobs(
        prob_map=prob_map,
        sr_mask=sr_mask,
        cat_excl_mask=cat_excl_mask,
        tf_patch=tf_patch,
        patch_m=patch_m,
        prob_threshold=prob_threshold,
        min_area_m2=min_area_m2,
        dense_cluster_thresh_m2=1500.0,
        crs=cog_crs,
    )

    if len(blobs_gdf) > 0:
        blobs_gdf.to_file(out_gpkg, layer=blob_layer, driver="GPKG")

    if args.skip_sam2:
        print(f"\nDone (--skip-sam2) in {time.time() - t_start:.1f}s")
        return 0

    # [Phase 4b] SAM 2.1 refinement
    det_gdf = refine_with_sam2(
        cog_path=cog_path,
        blobs_gdf=seeds_gdf,
        sam2_model_id=sam2_model_id,
        pad_m=sam2_pad_m,
        max_crop_m=sam2_max_crop_m,
        min_area_m2=min_area_m2,
        max_area_m2=max_area_m2,
        min_sam2_iou=min_sam2_iou,
        min_solidity=min_solidity,
        min_rectangularity=min_rectangularity,
        device=device,
    )

    det_gdf = deduplicate_polygons(det_gdf, iou_thresh=0.40)

    # Compute exact overlap with unbuffered Catastro buildings and filter
    if len(det_gdf) > 0:
        bld_union = unary_union([g for g in bld_gdf.geometry if g is not None and not g.is_empty])
        ov_pcts = []
        for g in det_gdf.geometry:
            ov = (g.intersection(bld_union).area / max(g.area, 1e-6)) * 100.0
            ov_pcts.append(round(float(ov), 2))
        det_gdf["catastro_overlap_pct"] = ov_pcts
        det_gdf = det_gdf[det_gdf["catastro_overlap_pct"] <= max_cat_ov_pct].copy().reset_index(drop=True)

        # Join zoning (CLA.shp) and parcel info via representative point
        rep_pts = det_gdf.copy()
        rep_pts["geometry"] = det_gdf.geometry.representative_point()

        z_join = gpd.sjoin(
            rep_pts[["geometry"]],
            sr_gdf[["ETIQUETA", "ETIPLAN", "TXTPLAN", "geometry"]],
            how="left",
            predicate="within",
        )
        z_join = z_join[~z_join.index.duplicated(keep="first")]
        det_gdf["ETIQUETA"] = z_join["ETIQUETA"].values
        det_gdf["ETIPLAN"] = z_join["ETIPLAN"].values
        det_gdf["TXTPLAN"] = z_join["TXTPLAN"].values

        p_join = gpd.sjoin(
            rep_pts[["geometry"]],
            parc_gdf[["nationalCadastralReference", "areaValue", "geometry"]],
            how="left",
            predicate="within",
        )
        p_join = p_join[~p_join.index.duplicated(keep="first")]
        det_gdf["parcel_rc"] = p_join["nationalCadastralReference"].values
        det_gdf["parcel_area_m2"] = p_join["areaValue"].values

        det_gdf["det_id"] = np.arange(1, len(det_gdf) + 1)
        det_gdf["dino_model"] = dino_model_id
        det_gdf["run_tag"] = run_tag
        det_gdf.to_file(out_gpkg, layer=sam2_layer, driver="GPKG")

    # Summary stats
    print(f"\n=== STAGE 2 SUMMARY ({run_tag}) ===")
    print(f"Total runtime: {time.time() - t_start:.1f}s")
    if metrics is not None:
        print(f"DINO 5-fold CV: ROC-AUC={metrics['auc']:.4f} | P={metrics['precision']:.4f} | R={metrics['recall']:.4f}")
    else:
        print("DINO 5-fold CV: reused existing RoofProb GeoTIFF")
    n_dense = int((blobs_gdf["is_dense_cluster"] == 1).sum()) if len(blobs_gdf) else 0
    print(f"DINO candidate blobs: {len(blobs_gdf)} (dense_clusters={n_dense}) | SAM2 seeds={len(seeds_gdf)}")
    print(f"SAM 2.1 unmapped detections ({sam2_layer}): {len(det_gdf)}")
    if len(det_gdf) > 0:
        print(f"Total detected area: {det_gdf['area_m2'].sum():.1f} m2")
        print("By ETIQUETA:", det_gdf["ETIQUETA"].fillna("NULL").value_counts().to_dict())
        centroids = det_gdf.geometry.centroid
        srpt_cluster = ((centroids.x >= 336350) & (centroids.x <= 336720) & (centroids.y >= 3101300) & (centroids.y <= 3101620)).sum()
        oval_c = ((centroids.x >= 335900) & (centroids.x <= 336350) & (centroids.y >= 3100250) & (centroids.y <= 3100720)).sum()
        print(f"Inside NW camping park (336350..336720, 3101300..3101620): {int(srpt_cluster)}")
        print(f"Inside Oval C (335900..336350, 3100250..3100720): {int(oval_c)}")
    print(f"Output GeoPackage: {out_gpkg}")
    print(f"Output RoofProb TIF: {out_prob_tif}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
