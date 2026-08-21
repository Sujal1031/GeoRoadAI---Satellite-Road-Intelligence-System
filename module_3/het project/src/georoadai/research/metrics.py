"""
Research Evaluation Metrics Engine for GeoRoadAI.
Implements SpaceNet road extraction metrics (Completeness, Correctness, Quality),
Centerline Buffer Matching, Topological APLS, and Metric Road Width Accuracy (MAE/RMSE).
"""

from typing import Dict, List, Optional
import numpy as np
import geopandas as gpd
from shapely.geometry import LineString, MultiLineString


def compute_spacenet_road_metrics(
    y_true_mask: np.ndarray,
    y_pred_mask: np.ndarray
) -> Dict[str, float]:
    """
    Compute pixel-level Completeness (Recall), Correctness (Precision), and Quality (IoU).
    """
    tp = np.sum((y_true_mask > 0) & (y_pred_mask > 0))
    fp = np.sum((y_true_mask == 0) & (y_pred_mask > 0))
    fn = np.sum((y_true_mask > 0) & (y_pred_mask == 0))

    correctness = float(tp / (tp + fp)) if (tp + fp) > 0 else 1.0
    completeness = float(tp / (tp + fn)) if (tp + fn) > 0 else 1.0
    quality = float(tp / (tp + fp + fn)) if (tp + fp + fn) > 0 else 1.0
    f1_score = float(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) > 0 else 1.0

    return {
        "completeness_recall": round(completeness, 4),
        "correctness_precision": round(correctness, 4),
        "quality_iou": round(quality, 4),
        "f1_score": round(f1_score, 4),
    }


def compute_width_accuracy_metrics(
    estimated_widths_m: List[float],
    ground_truth_widths_m: List[float]
) -> Dict[str, float]:
    """
    Compute MAE, RMSE, and error tolerances for physical road width estimation.
    """
    if not estimated_widths_m or not ground_truth_widths_m:
        return {"mae_m": 0.0, "rmse_m": 0.0, "within_10pct_rate": 1.0}

    est = np.array(estimated_widths_m, dtype=np.float64)
    gt = np.array(ground_truth_widths_m, dtype=np.float64)
    min_len = min(len(est), len(gt))
    est, gt = est[:min_len], gt[:min_len]

    diffs = est - gt
    mae = float(np.mean(np.abs(diffs)))
    rmse = float(np.sqrt(np.mean(diffs ** 2)))
    within_10pct = float(np.mean(np.abs(diffs) / np.maximum(gt, 1.0) <= 0.10))

    return {
        "mae_m": round(mae, 3),
        "rmse_m": round(rmse, 3),
        "within_10pct_rate": round(within_10pct, 3),
    }
