"""Stage 2 Streaming Coastal Corridor Detector (DINOv2 + SAM 2.1 + Pre-Filters).

Runs municipality-by-municipality on NVIDIA RTX 5070 (CUDA bf16) using System
Python 3.12. Leaves Stage 3 VLM classification cleanly queued for tomorrow.

Key scaling features:
  1. Streams 518x518 windows (0.25 m/px = 129.5 m) ONLY over coastal SR* polygons
     directly from each municipality's zero-copy EPSG:4083 ortho VRT, projecting
     frozen DINOv2 embeddings -> probability on the fly (<25 MB RAM per muni).
  2. Trains a 2-round PU logistic probe from local coastal Catastro roofs vs.
     rural background (falling back to a pooled coastal probe if a tiny coastal
     strip has too few positive training patches).
  3. Runs SAM 2.1 (facebook/sam2.1-hiera-large) with strict_p90 filters +
     dense-cluster (>1,500 m2) 5x5 peak splitting.
  4. Joins zoning (ETIQUETA, TXTPLAN), Protected Natural Area (eennpp.shp),
     Catastro parcel (parcel_rc, parcel_area_m2), exact catastro_overlap_m2,
     and calibrated HSV spectral cues (pool_in_pct, near_pool_25m_m2, green_roof_pct).
  5. Pre-tags deterministic rules so tomorrow's Stage 3 only classifies real
     unknowns (prefilter_tag = 'pending_vlm'):
       - 'ampliacion_o_solape_catastro' if catastro_overlap_m2 > 50 m2
       - 'hsv_ghost_pool' if pool_in_pct >= 12% and pool_in_max_cc_m2 >= 15 m2
       - 'pending_vlm' otherwise.
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple

import cv2
import geopandas as gpd
import joblib
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, rasterize, shapes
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


ENP_SHP = Path(r"H:\My Drive\Programming & GIS\GIS & Mapping\data\eennpp\eennpp.shp")
DINO_MODEL_ID = "facebook/dinov2-with-registers-large"
SAM2_MODEL_ID = "facebook/sam2.1-hiera-large"


def make_sliding_starts(full_len: int, win_len: int, stride: int) -> List[int]:
    if full_len <= win_len:
        return [0]
    starts = list(range(0, full_len - win_len + 1, stride))
    if starts[-1] != full_len - win_len:
        starts.append(full_len - win_len)
    return starts


def read_window_rgb_25cm(
    src: rasterio.DatasetReader,
    left: float,
    top: float,
    x0_px: int,
    y0_px: int,
    win_px: int,
    gsd_m: float,
) -> np.ndarray:
    w_left = left + x0_px * gsd_m
    w_right = w_left + win_px * gsd_m
    w_top = top - y0_px * gsd_m
    w_bottom = w_top - win_px * gsd_m
    rwin = from_bounds(w_left, w_bottom, w_right, w_top, transform=src.transform)
    rgb = src.read(
        [1, 2, 3],
        window=rwin,
        out_shape=(3, win_px, win_px),
        resampling=Resampling.bilinear,
        boundless=True,
        fill_value=0,
    )
    return np.transpose(rgb, (1, 2, 0))


def train_pu_probe_from_samples(
    X_pos: np.ndarray,
    X_neg: np.ndarray,
    pu_neg_thresh: float = 0.30,
) -> Tuple[LogisticRegression, Dict[str, float]]:
    rng = np.random.default_rng(42)
    n_pos = min(len(X_pos), 18000)
    n_neg = min(len(X_neg), max(n_pos * 3, 25000))
    pos_idx = rng.choice(len(X_pos), size=n_pos, replace=False) if len(X_pos) > n_pos else np.arange(len(X_pos))
    neg_idx = rng.choice(len(X_neg), size=n_neg, replace=False) if len(X_neg) > n_neg else np.arange(len(X_neg))

    Xp = X_pos[pos_idx]
    Xn = X_neg[neg_idx]
    X1 = np.vstack([Xp, Xn])
    y1 = np.concatenate([np.ones(len(Xp), dtype=np.int32), np.zeros(len(Xn), dtype=np.int32)])

    clf1 = LogisticRegression(C=1.0, max_iter=500, class_weight="balanced", solver="lbfgs")
    clf1.fit(X1, y1)

    # Round 2 PU: drop high-probability unmapped roofs from negative pool
    p_neg = clf1.predict_proba(Xn)[:, 1]
    clean_mask = p_neg < pu_neg_thresh
    if int(clean_mask.sum()) >= max(200, len(Xp) // 2):
        Xn2 = Xn[clean_mask]
    else:
        Xn2 = Xn

    X2 = np.vstack([Xp, Xn2])
    y2 = np.concatenate([np.ones(len(Xp), dtype=np.int32), np.zeros(len(Xn2), dtype=np.int32)])

    # Quick 3-fold CV metric
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    aucs, precs, recs = [], [], []
    for tr, va in skf.split(X2, y2):
        c = LogisticRegression(C=1.0, max_iter=500, class_weight="balanced", solver="lbfgs")
        c.fit(X2[tr], y2[tr])
        pr = c.predict_proba(X2[va])[:, 1]
        pred = (pr >= 0.5).astype(np.int32)
        aucs.append(roc_auc_score(y2[va], pr))
        precs.append(precision_score(y2[va], pred, zero_division=0))
        recs.append(recall_score(y2[va], pred, zero_division=0))

    clf2 = LogisticRegression(C=1.0, max_iter=500, class_weight="balanced", solver="lbfgs")
    clf2.fit(X2, y2)
    metrics = {
        "n_pos": int(len(Xp)),
        "n_neg_clean": int(len(Xn2)),
        "cv_auc": round(float(np.mean(aucs)), 4),
        "cv_prec": round(float(np.mean(precs)), 4),
        "cv_rec": round(float(np.mean(recs)), 4),
    }
    return clf2, metrics


def extract_blobs_with_cluster_splitting(
    prob_map: np.ndarray,
    cand_mask: np.ndarray,
    tf_patch,
    crs: str,
    patch_m: float,
    prob_threshold: float = 0.90,
    min_blob_m2: float = 12.0,
    dense_cluster_m2: float = 1500.0,
) -> gpd.GeoDataFrame:
    bin_mask = ((prob_map >= prob_threshold) & cand_mask).astype(np.uint8)
    num_l, labels, stats, _ = cv2.connectedComponentsWithStats(bin_mask, connectivity=8)
    patch_area = patch_m * patch_m
    rows = []
    blob_id = 0

    for lbl in range(1, num_l):
        n_px = int(stats[lbl, cv2.CC_STAT_AREA])
        area_m2 = n_px * patch_area
        if area_m2 < min_blob_m2:
            continue
        comp_mask = labels == lbl
        p_vals = prob_map[comp_mask]
        p_max = float(p_vals.max())
        p_mean = float(p_vals.mean())

        if area_m2 <= dense_cluster_m2:
            geoms = [shape(g) for g, v in shapes(comp_mask.astype(np.uint8), mask=comp_mask, transform=tf_patch) if v == 1]
            if not geoms:
                continue
            poly = make_valid(unary_union(geoms))
            ys, xs = np.where(comp_mask)
            best_i = int(np.argmax(prob_map[ys, xs]))
            seed_x, seed_y = tf_patch * (xs[best_i] + 0.5, ys[best_i] + 0.5)
            blob_id += 1
            rows.append({
                "blob_id": blob_id,
                "from_dense_cluster": 0,
                "blob_area_m2": round(area_m2, 1),
                "dino_prob_max": round(p_max, 4),
                "dino_prob_mean": round(p_mean, 4),
                "seed_x": float(seed_x),
                "seed_y": float(seed_y),
                "geometry": poly,
            })
        else:
            # Dense informal cluster (e.g. camping park): split via 5x5 local maxima peaks
            sub_prob = np.where(comp_mask, prob_map, 0.0).astype(np.float32)
            dil = cv2.dilate(sub_prob, np.ones((5, 5), dtype=np.uint8))
            peaks = (sub_prob == dil) & comp_mask & (sub_prob >= prob_threshold)
            pys, pxs = np.where(peaks)
            # Greedy minimum separation of 3 patches (~10.5 m)
            order = np.argsort(-sub_prob[pys, pxs])
            chosen: List[Tuple[int, int]] = []
            for oi in order:
                py, px = int(pys[oi]), int(pxs[oi])
                if all((py - cy) ** 2 + (px - cx) ** 2 >= 9 for cy, cx in chosen):
                    chosen.append((py, px))
            for py, px in chosen:
                sx, sy = tf_patch * (px + 0.5, py + 0.5)
                half = patch_m * 2.0
                bpoly = box(sx - half, sy - half, sx + half, sy + half)
                blob_id += 1
                rows.append({
                    "blob_id": blob_id,
                    "from_dense_cluster": 1,
                    "blob_area_m2": round((2 * half) ** 2, 1),
                    "dino_prob_max": round(float(sub_prob[py, px]), 4),
                    "dino_prob_mean": round(p_mean, 4),
                    "seed_x": float(sx),
                    "seed_y": float(sy),
                    "geometry": bpoly,
                })

    if not rows:
        return gpd.GeoDataFrame(
            columns=["blob_id", "from_dense_cluster", "blob_area_m2", "dino_prob_max", "dino_prob_mean", "seed_x", "seed_y", "geometry"],
            crs=crs,
        )
    return gpd.GeoDataFrame(rows, crs=crs)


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


def compute_spectral_cues(src: rasterio.DatasetReader, geom, buffer_m: float = 25.0) -> Dict[str, float]:
    b = geom.bounds
    cb = src.bounds
    cminx = max(cb.left, b[0] - buffer_m)
    cminy = max(cb.bottom, b[1] - buffer_m)
    cmaxx = min(cb.right, b[2] + buffer_m)
    cmaxy = min(cb.top, b[3] + buffer_m)
    win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
    if win.width <= 0 or win.height <= 0:
        return {"pool_in_pct": 0.0, "pool_in_max_cc_m2": 0.0, "near_pool_25m_m2": 0.0, "green_roof_pct": 0.0}
    rgb = np.transpose(src.read([1, 2, 3], window=win, boundless=True, fill_value=0), (1, 2, 0))
    wt = src.window_transform(win)
    px_m2 = abs(float(src.transform.a) * float(src.transform.e))
    inside = ~geometry_mask([geom], out_shape=rgb.shape[:2], transform=wt, all_touched=False)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    r_ch = rgb[:, :, 0].astype(np.int16)
    g_ch = rgb[:, :, 1].astype(np.int16)
    b_ch = rgb[:, :, 2].astype(np.int16)

    pool_px = (h >= 96) & (h <= 128) & (s >= 60) & (v >= 75) & ((b_ch - g_ch) >= 5) & ((b_ch - r_ch) >= 25)
    green_roof_px = (h >= 65) & (h <= 95) & (s >= 35) & (v >= 70) & ((g_ch - r_ch) >= 10)

    n_in = max(int(inside.sum()), 1)
    p_in = pool_px & inside
    pool_in_pct = 100.0 * int(p_in.sum()) / n_in
    green_roof_pct = 100.0 * int((green_roof_px & inside).sum()) / n_in

    num_i, _, st_i, _ = cv2.connectedComponentsWithStats(p_in.astype(np.uint8), connectivity=8)
    pool_in_max_cc_m2 = max((float(st_i[i, cv2.CC_STAT_AREA]) * px_m2 for i in range(1, num_i)), default=0.0)

    num_o, _, st_o, _ = cv2.connectedComponentsWithStats((pool_px & (~inside)).astype(np.uint8), connectivity=8)
    max_out_cc = max((float(st_o[i, cv2.CC_STAT_AREA]) * px_m2 for i in range(1, num_o)), default=0.0)
    near_pool_25m_m2 = max_out_cc if max_out_cc >= 2.5 else 0.0

    return {
        "pool_in_pct": round(pool_in_pct, 2),
        "pool_in_max_cc_m2": round(pool_in_max_cc_m2, 2),
        "near_pool_25m_m2": round(near_pool_25m_m2, 2),
        "green_roof_pct": round(green_roof_pct, 2),
    }


def scan_municipality(
    muni: Dict,
    corridor_dir: Path,
    dino_model,
    dino_mean: np.ndarray,
    dino_std: np.ndarray,
    patch_size: int,
    n_prefix: int,
    sam_model,
    sam_processor,
    enp_clean: gpd.GeoDataFrame,
    shared_probe_path: Path,
    device: str,
    batch_size: int = 8,
    force: bool = False,
) -> Dict:
    t0 = time.time()
    code = muni["codmun"]
    slug = muni["slug"]
    mname = muni["municipio"]
    out_gpkg = corridor_dir / f"{code}_{slug}_stage2_candidates.gpkg"
    out_meta = corridor_dir / f"{code}_{slug}_stage2_meta.json"
    prob_tif = corridor_dir / f"{code}_{slug}_dino_prob.tif"
    ortho_vrt = corridor_dir / f"{code}_{slug}_ortho_4083.vrt"

    if out_gpkg.exists() and out_meta.exists() and not force:
        print(f"  [{code} {mname}] Reusing existing {out_gpkg.name}")
        return json.loads(out_meta.read_text(encoding="utf-8"))

    if not ortho_vrt.exists():
        raise RuntimeError(f"Missing ortho VRT for {code} {mname}: {ortho_vrt}")

    stage0_gpkg = Path(muni["stage0_gpkg"])
    cat_gpkg = Path(muni["catastro_gpkg"])
    sr_gdf = gpd.read_file(stage0_gpkg, layer="sr_coastal")
    cz_gdf = gpd.read_file(stage0_gpkg, layer="coastal_zone")
    if len(sr_gdf) == 0:
        print(f"  [{code} {mname}] 0 coastal SR polygons; writing empty candidates.")
        empty = gpd.GeoDataFrame(columns=["det_id", "codmun", "municipio", "prefilter_tag", "geometry"], crs="EPSG:4083")
        empty.to_file(out_gpkg, layer="sam2_candidates_p90", driver="GPKG")
        rec = {"codmun": code, "slug": slug, "municipio": mname, "candidates_total": 0, "pending_vlm": 0, "overlaps_gt50": 0, "hsv_pools": 0, "elapsed_s": 0.1}
        out_meta.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        return rec

    cz_poly = cz_gdf.geometry.iloc[0]
    with rasterio.open(ortho_vrt) as src:
        vrt_bounds = src.bounds
        vrt_crs = str(src.crs)

    # Tight patch grid over the coastal zone bounds
    cb = cz_poly.bounds
    left = max(vrt_bounds.left, cb[0] - 32.0)
    bottom = max(vrt_bounds.bottom, cb[1] - 32.0)
    right = min(vrt_bounds.right, cb[2] + 32.0)
    top = min(vrt_bounds.top, cb[3] + 32.0)

    dino_gsd_m = 0.25
    patch_m = dino_gsd_m * patch_size  # 3.50 m
    img_w = int(math.ceil((right - left) / dino_gsd_m / patch_size) * patch_size)
    img_h = int(math.ceil((top - bottom) / dino_gsd_m / patch_size) * patch_size)
    wp = img_w // patch_size
    hp = img_h // patch_size
    tf_patch = from_origin(left, top, patch_m, patch_m)

    bbox_q = (left, bottom, right, top)
    bld_gdf = gpd.read_file(cat_gpkg, layer="buildings", bbox=bbox_q).to_crs(vrt_crs)
    bld_gdf = bld_gdf[bld_gdf.geometry.intersects(cz_poly.buffer(50.0))].copy()
    parc_gdf = gpd.read_file(cat_gpkg, layer="cadastral_parcels", bbox=bbox_q).to_crs(vrt_crs)
    parc_gdf = parc_gdf[parc_gdf.geometry.intersects(cz_poly.buffer(50.0))].copy()

    sr_mask = rasterize(
        [(g, 1) for g in sr_gdf.geometry if g is not None and not g.is_empty],
        out_shape=(hp, wp), transform=tf_patch, fill=0, dtype=np.uint8,
    ).astype(bool)

    non_agri = bld_gdf[bld_gdf["currentUse"].fillna("") != "2_agriculture"] if "currentUse" in bld_gdf.columns else bld_gdf
    pos_geoms = []
    for g in non_agri.geometry:
        if g is None or g.is_empty:
            continue
        ge = g.buffer(-1.0)
        if not ge.is_empty and ge.area >= 4.0:
            pos_geoms.append((ge, 1))
        elif g.area >= 20.0:
            pos_geoms.append((g, 1))
    pos_mask = rasterize(pos_geoms, out_shape=(hp, wp), transform=tf_patch, fill=0, dtype=np.uint8).astype(bool) if pos_geoms else np.zeros((hp, wp), dtype=bool)

    bld_dil = [(g.buffer(10.0), 1) for g in bld_gdf.geometry if g is not None and not g.is_empty]
    dil_mask = rasterize(bld_dil, out_shape=(hp, wp), transform=tf_patch, fill=0, dtype=np.uint8).astype(bool) if bld_dil else np.zeros((hp, wp), dtype=bool)
    neg_pool_mask = (~dil_mask) & sr_mask

    bld_excl = [(g.buffer(2.5), 1) for g in bld_gdf.geometry if g is not None and not g.is_empty]
    cat_excl_mask = rasterize(bld_excl, out_shape=(hp, wp), transform=tf_patch, fill=0, dtype=np.uint8).astype(bool) if bld_excl else np.zeros((hp, wp), dtype=bool)

    win_px = 518
    stride_px = 448
    p_win = win_px // patch_size
    ys = make_sliding_starts(img_h, win_px, stride_px)
    xs = make_sliding_starts(img_w, win_px, stride_px)

    # Filter windows intersecting SR* (for inference) and positive-rich windows (for local probe training)
    sr_windows = []
    pos_windows = []
    for y0 in ys:
        py0, py1 = y0 // patch_size, min(hp, y0 // patch_size + p_win)
        for x0 in xs:
            px0, px1 = x0 // patch_size, min(wp, x0 // patch_size + p_win)
            if sr_mask[py0:py1, px0:px1].any():
                sr_windows.append((y0, x0))
            if pos_mask[py0:py1, px0:px1].sum() >= 6:
                pos_windows.append((y0, x0))

    print(f"  [{code} {mname}] Grid {wp}x{hp} | SR windows={len(sr_windows)} | pos windows={len(pos_windows)} | Catastro blds={len(bld_gdf)}")

    # Reuse existing RoofProb GeoTIFF if already computed (resumable crash recovery)
    if prob_tif.exists() and not force:
        with rasterio.open(prob_tif) as psrc:
            prob_map = psrc.read(1).astype(np.float32)
            tf_patch = psrc.transform
            hp, wp = prob_map.shape
            patch_m = abs(float(tf_patch.a))
        probe_metrics = {"reused_prob_tif": True}
        print(f"    Reusing existing {prob_tif.name} ({wp}x{hp})")
    else:
        # Phase A: Train local PU probe (or fallback to shared probe if too few positives)
        rng = np.random.default_rng(42)
        sample_pos_w = [pos_windows[i] for i in rng.choice(len(pos_windows), size=min(len(pos_windows), 75), replace=False)] if pos_windows else []
        sample_neg_w = [sr_windows[i] for i in rng.choice(len(sr_windows), size=min(len(sr_windows), 65), replace=False)] if sr_windows else []
        train_windows = list(dict.fromkeys(sample_pos_w + sample_neg_w))

        X_pos_list, X_neg_list = [], []
        with rasterio.open(ortho_vrt) as src, torch.inference_mode():
            for i in range(0, len(train_windows), batch_size):
                bcoords = train_windows[i : i + batch_size]
                crops = []
                for y0, x0 in bcoords:
                    arr = read_window_rgb_25cm(src, left, top, x0, y0, win_px, dino_gsd_m).astype(np.float32) / 255.0
                    crops.append(((arr - dino_mean) / dino_std).transpose(2, 0, 1))
                pv = torch.from_numpy(np.stack(crops, axis=0)).to(device, dtype=torch.bfloat16)
                out = dino_model(pixel_values=pv)
                toks = out.last_hidden_state[:, n_prefix:, :].float().cpu().numpy()
                norms = np.linalg.norm(toks, axis=-1, keepdims=True) + 1e-6
                toks = (toks / norms).reshape(len(bcoords), p_win, p_win, -1)
                for bi, (y0, x0) in enumerate(bcoords):
                    py0, px0 = y0 // patch_size, x0 // patch_size
                    py1, px1 = min(hp, py0 + p_win), min(wp, px0 + p_win)
                    sub_t = toks[bi, : py1 - py0, : px1 - px0]
                    pm = pos_mask[py0:py1, px0:px1]
                    nm = neg_pool_mask[py0:py1, px0:px1]
                    if pm.any():
                        X_pos_list.append(sub_t[pm])
                    if nm.any():
                        X_neg_list.append(sub_t[nm])

        X_pos = np.vstack(X_pos_list) if X_pos_list else np.empty((0, 1024), dtype=np.float32)
        X_neg = np.vstack(X_neg_list) if X_neg_list else np.empty((0, 1024), dtype=np.float32)

        if len(X_pos) >= 60 and len(X_neg) >= 300:
            probe, probe_metrics = train_pu_probe_from_samples(X_pos, X_neg)
            if not shared_probe_path.exists() and len(X_pos) >= 500:
                joblib.dump(probe, shared_probe_path)
            print(f"    Local PU probe: {probe_metrics}")
        elif shared_probe_path.exists():
            probe = joblib.load(shared_probe_path)
            probe_metrics = {"fallback_shared_probe": True, "n_pos": int(len(X_pos)), "n_neg": int(len(X_neg))}
            print(f"    Using shared coastal probe (local pos={len(X_pos)})")
        else:
            raise RuntimeError(f"Insufficient training samples for {code} {mname} (pos={len(X_pos)}, neg={len(X_neg)})")

        coef = probe.coef_[0].astype(np.float32)
        intercept = float(probe.intercept_[0])

        # Phase B: Stream DINOv2 inference over SR* windows ONLY -> tiny 2D float32 prob_map
        prob_sum = np.zeros((hp, wp), dtype=np.float32)
        prob_w = np.zeros((hp, wp), dtype=np.float32)
        wy = np.hanning(p_win + 2)[1:-1].astype(np.float32)
        wx = np.hanning(p_win + 2)[1:-1].astype(np.float32)
        w_patch = np.clip(np.outer(wy, wx), 0.15, 1.0)

        t_inf = time.time()
        with rasterio.open(ortho_vrt) as src, torch.inference_mode():
            for i in range(0, len(sr_windows), batch_size):
                bcoords = sr_windows[i : i + batch_size]
                crops = []
                for y0, x0 in bcoords:
                    arr = read_window_rgb_25cm(src, left, top, x0, y0, win_px, dino_gsd_m).astype(np.float32) / 255.0
                    crops.append(((arr - dino_mean) / dino_std).transpose(2, 0, 1))
                pv = torch.from_numpy(np.stack(crops, axis=0)).to(device, dtype=torch.bfloat16)
                out = dino_model(pixel_values=pv)
                toks = out.last_hidden_state[:, n_prefix:, :].float().cpu().numpy()
                norms = np.linalg.norm(toks, axis=-1, keepdims=True) + 1e-6
                toks = toks / norms
                logits = np.tensordot(toks, coef, axes=([-1], [0])) + intercept
                probs = (1.0 / (1.0 + np.exp(-np.clip(logits, -20.0, 20.0)))).reshape(len(bcoords), p_win, p_win)
                for bi, (y0, x0) in enumerate(bcoords):
                    py0, px0 = y0 // patch_size, x0 // patch_size
                    py1, px1 = min(hp, py0 + p_win), min(wp, px0 + p_win)
                    sh, sw = py1 - py0, px1 - px0
                    prob_sum[py0:py1, px0:px1] += probs[bi, :sh, :sw] * w_patch[:sh, :sw]
                    prob_w[py0:py1, px0:px1] += w_patch[:sh, :sw]

        prob_map = np.where(prob_w > 0, prob_sum / np.maximum(prob_w, 1e-6), 0.0).astype(np.float32)
        print(f"    DINOv2 streaming done in {time.time() - t_inf:.1f}s ({len(sr_windows)} windows)")

        # Save compact RoofProb GeoTIFF
        with rasterio.open(
            prob_tif, "w", driver="GTiff", height=hp, width=wp, count=1,
            dtype="float32", crs=vrt_crs, transform=tf_patch, compress="DEFLATE",
        ) as dst:
            dst.write(prob_map, 1)

    # Phase C: Candidate blobs + SAM 2.1 refinement (strict_p90)
    cand_mask = sr_mask & (~cat_excl_mask)
    blobs_gdf = extract_blobs_with_cluster_splitting(prob_map, cand_mask, tf_patch, vrt_crs, patch_m, prob_threshold=0.90)
    print(f"    DINO blobs (p>=0.90): {len(blobs_gdf)} (dense_split={int(blobs_gdf['from_dense_cluster'].sum()) if len(blobs_gdf) else 0})")

    detections = []
    t_sam = time.time()
    if len(blobs_gdf) > 0:
        with rasterio.open(ortho_vrt) as src, torch.inference_mode():
            cb_v = src.bounds
            for idx, row in blobs_gdf.iterrows():
                bx0, by0, bx1, by1 = row.geometry.bounds
                pad = 6.0
                span = min(max(bx1 - bx0, by1 - by0) + 2 * pad, 96.0)
                cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
                cminx, cmaxx = max(cb_v.left, cx - span * 0.5), min(cb_v.right, cx + span * 0.5)
                cminy, cmaxy = max(cb_v.bottom, cy - span * 0.5), min(cb_v.top, cy + span * 0.5)
                win = from_bounds(cminx, cminy, cmaxx, cmaxy, transform=src.transform).round_offsets().round_lengths()
                if win.width < 16 or win.height < 16:
                    continue
                rgb = np.transpose(src.read([1, 2, 3], window=win, boundless=True, fill_value=0), (1, 2, 0))
                if rgb.std() < 1.0:
                    continue
                crop_tf = src.window_transform(win)
                h_c, w_c = rgb.shape[:2]

                # Pixel coordinates of prompt box + positive seed point
                inv_tf = ~crop_tf
                px0, py1_p = inv_tf * (bx0, by0)
                px1, py0_p = inv_tf * (bx1, by1)
                sx_p, sy_p = inv_tf * (float(row["seed_x"]), float(row["seed_y"]))
                pbox = [
                    float(np.clip(min(px0, px1), 0, w_c - 1)),
                    float(np.clip(min(py0_p, py1_p), 0, h_c - 1)),
                    float(np.clip(max(px0, px1), 1, w_c - 1)),
                    float(np.clip(max(py0_p, py1_p), 1, h_c - 1)),
                ]
                pt = [float(np.clip(sx_p, 0, w_c - 1)), float(np.clip(sy_p, 0, h_c - 1))]

                inputs = sam_processor(
                    images=rgb,
                    input_boxes=[[pbox]],
                    input_points=[[[pt]]],
                    input_labels=[[[1]]],
                    return_tensors="pt",
                )
                outputs = sam_model(
                    pixel_values=inputs["pixel_values"].to(device, dtype=torch.bfloat16),
                    input_boxes=inputs["input_boxes"].to(device),
                    input_points=inputs["input_points"].to(device),
                    input_labels=inputs["input_labels"].to(device),
                    multimask_output=True,
                )
                masks_list = sam_processor.post_process_masks(
                    outputs.pred_masks.cpu(),
                    inputs["original_sizes"],
                )
                cand_masks = masks_list[0][0].numpy()
                iou_scores = outputs.iou_scores[0, 0].float().cpu().numpy()

                chosen = None
                for mi in np.argsort(-iou_scores):
                    iou_val = float(iou_scores[mi])
                    if iou_val < 0.72:
                        continue
                    m = (cand_masks[mi] > 0).astype(np.uint8)
                    if m.sum() == 0:
                        continue
                    geoms = [shape(g) for g, v in shapes(m, mask=m.astype(bool), transform=crop_tf) if v == 1]
                    if not geoms:
                        continue
                    poly = make_valid(unary_union(geoms)).simplify(0.25, preserve_topology=True)
                    poly = make_valid(poly)
                    if not (20.0 <= poly.area <= 800.0):
                        continue
                    sol = float(poly.area / max(poly.convex_hull.area, 1e-6))
                    rect = float(poly.area / max(poly.minimum_rotated_rectangle.area, 1e-6))
                    if sol < 0.68 or rect < 0.52:
                        continue
                    chosen = (poly, iou_val, sol, rect)
                    break

                if chosen is None:
                    continue
                poly, iou_val, sol, rect = chosen
                detections.append({
                    "det_id": len(detections) + 1,
                    "codmun": code,
                    "municipio": mname,
                    "blob_id": int(row["blob_id"]),
                    "from_dense_cluster": int(row["from_dense_cluster"]),
                    "area_m2": round(float(poly.area), 2),
                    "dino_prob_max": float(row["dino_prob_max"]),
                    "dino_prob_mean": float(row["dino_prob_mean"]),
                    "sam2_iou": round(iou_val, 4),
                    "solidity": round(sol, 3),
                    "rectangularity": round(rect, 3),
                    "geometry": poly,
                })

    print(f"    SAM 2.1 done in {time.time() - t_sam:.1f}s | raw_kept={len(detections)}")

    if detections:
        det_gdf = deduplicate_polygons(gpd.GeoDataFrame(detections, crs=vrt_crs), iou_thresh=0.40)
        # Compute exact Catastro overlap %, overlap m2, and filter <= 30%
        bld_sidx = bld_gdf.sindex if len(bld_gdf) else None
        ov_pcts, ov_m2s, keep_mask = [], [], []
        for g in det_gdf.geometry:
            ov_a = 0.0
            if bld_sidx is not None:
                c_idx = list(bld_sidx.intersection(g.bounds))
                if c_idx:
                    sub_b = bld_gdf.geometry.iloc[c_idx]
                    inter = g.intersection(unary_union(sub_b.values))
                    ov_a = float(inter.area)
            pct = 100.0 * ov_a / max(float(g.area), 1e-6)
            ov_pcts.append(round(pct, 2))
            ov_m2s.append(round(ov_a, 2))
            keep_mask.append(pct <= 30.0)
        det_gdf["catastro_overlap_pct"] = ov_pcts
        det_gdf["catastro_overlap_m2"] = ov_m2s
        det_gdf = det_gdf[keep_mask].reset_index(drop=True)

        # Ensure centroid still inside coastal SR*
        if len(det_gdf):
            pts = det_gdf.copy()
            pts["geometry"] = pts.geometry.representative_point()
            j_sr = gpd.sjoin(pts[["geometry"]], sr_gdf[["ETIQUETA", "TXTPLAN", "geometry"]], how="inner", predicate="within")
            j_sr = j_sr[~j_sr.index.duplicated(keep="first")]
            det_gdf = det_gdf.loc[j_sr.index].copy()
            det_gdf["ETIQUETA"] = j_sr["ETIQUETA"].values
            det_gdf["TXTPLAN"] = j_sr["TXTPLAN"].values
            det_gdf = det_gdf.reset_index(drop=True)
            det_gdf["det_id"] = np.arange(1, len(det_gdf) + 1)

        # Join ENP and Catastro parcel
        if len(det_gdf):
            pts = det_gdf.copy()
            pts["geometry"] = pts.geometry.representative_point()
            enp_loc = enp_clean[enp_clean.geometry.intersects(cz_poly)]
            if len(enp_loc):
                je = gpd.sjoin(pts[["geometry"]], enp_loc[["enp_name", "enp_cat", "geometry"]], how="left", predicate="within")
                je = je[~je.index.duplicated(keep="first")]
                det_gdf["enp_name"] = je["enp_name"].fillna("").values
                det_gdf["enp_cat"] = je["enp_cat"].fillna("").values
            else:
                det_gdf["enp_name"] = ""
                det_gdf["enp_cat"] = ""

            if len(parc_gdf):
                rc_col = "nationalCadastralReference" if "nationalCadastralReference" in parc_gdf.columns else parc_gdf.columns[0]
                av_col = "areaValue" if "areaValue" in parc_gdf.columns else None
                p_sub = parc_gdf[[rc_col, "geometry"] + ([av_col] if av_col else [])].copy()
                jp = gpd.sjoin(pts[["geometry"]], p_sub, how="left", predicate="within")
                jp = jp[~jp.index.duplicated(keep="first")]
                det_gdf["parcel_rc"] = jp[rc_col].fillna("").astype(str).values
                det_gdf["parcel_area_m2"] = jp[av_col].fillna(0.0).astype(float).round(1).values if av_col else 0.0
            else:
                det_gdf["parcel_rc"] = ""
                det_gdf["parcel_area_m2"] = 0.0

            # Spectral cues + deterministic prefilter_tag (ready for tomorrow's Stage 3!)
            p_in_p, p_in_cc, near_p, gr_p, tags = [], [], [], [], []
            with rasterio.open(ortho_vrt) as src:
                for _, row in det_gdf.iterrows():
                    cues = compute_spectral_cues(src, row.geometry, buffer_m=25.0)
                    p_in_p.append(cues["pool_in_pct"])
                    p_in_cc.append(cues["pool_in_max_cc_m2"])
                    near_p.append(cues["near_pool_25m_m2"])
                    gr_p.append(cues["green_roof_pct"])
                    if float(row["catastro_overlap_m2"]) > 50.0:
                        tags.append("ampliacion_o_solape_catastro")
                    elif cues["pool_in_pct"] >= 12.0 and cues["pool_in_max_cc_m2"] >= 15.0:
                        tags.append("hsv_ghost_pool")
                    else:
                        tags.append("pending_vlm")
            det_gdf["pool_in_pct"] = p_in_p
            det_gdf["pool_in_max_cc_m2"] = p_in_cc
            det_gdf["near_pool_25m_m2"] = near_p
            det_gdf["green_roof_pct"] = gr_p
            det_gdf["prefilter_tag"] = tags
    else:
        det_gdf = gpd.GeoDataFrame(
            columns=[
                "det_id", "codmun", "municipio", "blob_id", "from_dense_cluster", "area_m2",
                "dino_prob_max", "dino_prob_mean", "sam2_iou", "solidity", "rectangularity",
                "catastro_overlap_pct", "catastro_overlap_m2", "ETIQUETA", "TXTPLAN",
                "enp_name", "enp_cat", "parcel_rc", "parcel_area_m2", "pool_in_pct",
                "pool_in_max_cc_m2", "near_pool_25m_m2", "green_roof_pct", "prefilter_tag", "geometry",
            ],
            crs=vrt_crs,
        )

    if out_gpkg.exists():
        out_gpkg.unlink()
    blobs_gdf.to_file(out_gpkg, layer="dino_blobs_p90", driver="GPKG")
    det_gdf.to_file(out_gpkg, layer="sam2_candidates_p90", driver="GPKG")

    vc = det_gdf["prefilter_tag"].value_counts().to_dict() if len(det_gdf) else {}
    n_enp_c = int((det_gdf["enp_name"].fillna("") != "").sum()) if len(det_gdf) else 0
    rec = {
        "codmun": code,
        "slug": slug,
        "municipio": mname,
        "sr_windows": len(sr_windows),
        "probe_metrics": probe_metrics,
        "dino_blobs_p90": int(len(blobs_gdf)),
        "candidates_total": int(len(det_gdf)),
        "pending_vlm": int(vc.get("pending_vlm", 0)),
        "overlaps_gt50": int(vc.get("ampliacion_o_solape_catastro", 0)),
        "hsv_pools": int(vc.get("hsv_ghost_pool", 0)),
        "enp_candidates": n_enp_c,
        "near_pool_25m": int((det_gdf["near_pool_25m_m2"] >= 2.5).sum()) if len(det_gdf) else 0,
        "elapsed_s": round(time.time() - t0, 1),
    }
    out_meta.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"  DONE [{code} {mname}] in {rec['elapsed_s']}s | total={rec['candidates_total']} "
        f"(pending_vlm={rec['pending_vlm']}, ov>50m2={rec['overlaps_gt50']}, hsv_pools={rec['hsv_pools']}, ENP={n_enp_c})"
    )
    return rec


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage 2 streaming coastal scan across municipalities.")
    parser.add_argument("--corridor-dir", default=r"C:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor")
    parser.add_argument("--codmuns", default="", help="Comma-separated list of codmuns to scan.")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    t_all = time.time()
    corridor_dir = Path(args.corridor_dir)
    munis = json.loads((corridor_dir / "stage0_summary.json").read_text(encoding="utf-8"))
    sel = [x.strip() for x in args.codmuns.split(",") if x.strip()]
    if sel:
        munis = [m for m in munis if m["codmun"] in sel]

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"=== Stage 2 Coastal Corridor Scan | {len(munis)} municipalities | device={device} ===")

    enp_gdf = gpd.read_file(ENP_SHP).to_crs("EPSG:4083")
    ecols = [c for c in enp_gdf.columns if c != "geometry"]
    en_c = next((c for c in ecols if any(k in c.lower() for k in ["nombre", "denom", "name", "espacio"])), ecols[0])
    ec_c = next((c for c in ecols if any(k in c.lower() for k in ["categ", "tipo", "figura"])), en_c)
    enp_clean = enp_gdf[[en_c, ec_c, "geometry"]].rename(columns={en_c: "enp_name", ec_c: "enp_cat"}).copy()
    enp_clean["geometry"] = enp_clean.geometry.apply(lambda g: make_valid(g) if g is not None else g)

    # Load DINOv2 and SAM 2.1 ONCE for the whole batch!
    print(f"Loading DINOv2 ({DINO_MODEL_ID}) on {device} (bf16)...")
    dino_proc = AutoImageProcessor.from_pretrained(DINO_MODEL_ID)
    dino_model = AutoModel.from_pretrained(DINO_MODEL_ID, dtype=torch.bfloat16).to(device)
    dino_model.eval()
    patch_size = int(getattr(dino_model.config, "patch_size", 14))
    n_prefix = 1 + int(getattr(dino_model.config, "num_register_tokens", 0))
    dino_mean = np.array(getattr(dino_proc, "image_mean", [0.485, 0.456, 0.406]), dtype=np.float32)
    dino_std = np.array(getattr(dino_proc, "image_std", [0.229, 0.224, 0.225]), dtype=np.float32)

    print(f"Loading SAM 2.1 ({SAM2_MODEL_ID}) on {device} (bf16)...")
    sam_processor = Sam2Processor.from_pretrained(SAM2_MODEL_ID)
    sam_model = Sam2Model.from_pretrained(SAM2_MODEL_ID, dtype=torch.bfloat16).to(device)
    sam_model.eval()

    shared_probe_path = corridor_dir / "shared_coastal_dino_probe.joblib"
    results = []
    for m in munis:
        rec = scan_municipality(
            m, corridor_dir, dino_model, dino_mean, dino_std, patch_size, n_prefix,
            sam_model, sam_processor, enp_clean, shared_probe_path, device,
            batch_size=args.batch_size, force=args.force,
        )
        results.append(rec)
        gc.collect()
        if device == "cuda":
            torch.cuda.empty_cache()

    del dino_model, sam_model, sam_processor
    gc.collect()
    if device == "cuda":
        torch.cuda.empty_cache()

    print(f"\n=== STAGE 2 BATCH COMPLETE in {time.time() - t_all:.1f}s ===")
    for r in results:
        print(
            f"  {r['codmun']} {r['municipio']:20s} | cand={r['candidates_total']:4d} | "
            f"pending_vlm={r['pending_vlm']:4d} | ov>50m2={r['overlaps_gt50']:3d} | hsv_pools={r['hsv_pools']:2d} | ENP={r['enp_candidates']:3d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
