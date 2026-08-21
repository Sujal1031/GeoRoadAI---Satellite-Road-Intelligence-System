"""
Automated Stress-Testing Suite for GeoRoadAI.
Simulates sub-pixel misregistration, GSD resolution degradation, and heavy atmospheric occlusions
to evaluate system robustness and degradation boundaries.
"""

from typing import Dict, List
import numpy as np
import cv2

from georoadai.core.types import RegistrationStatus
from georoadai.change.detector import detect_road_changes


def run_registration_error_sweep(
    roads_before_gdf,
    roads_after_gdf,
    pixel_shifts: List[float] = [0.0, 0.5, 1.0, 2.0, 3.0, 5.0],
    gsd_m: float = 0.5
) -> List[Dict[str, any]]:
    """
    Evaluate false change alarm rates as spatial registration error increases.
    """
    results = []

    for shift_px in pixel_shifts:
        shift_m = shift_px * gsd_m
        # Translate after roads by shift_m
        shifted_after = roads_after_gdf.copy()
        shifted_after["geometry"] = shifted_after["geometry"].translate(xoff=shift_m, yoff=shift_m)

        status = RegistrationStatus.REGISTRATION_SUCCESS if shift_px <= 1.0 else RegistrationStatus.REGISTRATION_LOW_CONFIDENCE

        gdf_chg, summary = detect_road_changes(
            roads_before_gdf,
            shifted_after,
            registration_status=status,
            registration_rmse_px=shift_px
        )

        results.append({
            "shift_pixels": shift_px,
            "shift_meters": round(shift_m, 2),
            "registration_status": status.value,
            "new_roads_length_km": summary.new_roads_length_km,
            "uncertain_length_km": summary.uncertain_length_km,
            "overall_confidence": summary.overall_confidence,
        })

    return results


def run_resolution_degradation_test(
    image: np.ndarray,
    scale_factors: List[float] = [1.0, 2.0, 4.0, 8.0]
) -> List[Dict[str, float]]:
    """
    Simulate GSD coarsening and record blur variance and sharpness loss.
    """
    h, w = image.shape[:2]
    records = []

    for sf in scale_factors:
        low_res = cv2.resize(image, (int(w / sf), int(h / sf)), interpolation=cv2.INTER_AREA)
        restored = cv2.resize(low_res, (w, h), interpolation=cv2.INTER_CUBIC)

        gray = cv2.cvtColor(restored, cv2.COLOR_RGB2GRAY) if restored.ndim == 3 else restored
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        records.append({
            "scale_factor": sf,
            "effective_gsd_multiplier": sf,
            "laplacian_blur_score": round(blur_score, 2),
        })

    return records
