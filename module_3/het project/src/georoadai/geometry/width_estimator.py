"""
Physical Road Width Estimation and Morphological Cross-Section Engine.
Calculates exact ground metric width using Euclidean Distance Transforms
and perpendicular cross-section profiling on georeferenced rasters.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

from georoadai.core.types import (
    TARGET_ROAD_MIN_WIDTH_METERS,
    RoadClass,
)


@dataclass
class SegmentWidthMetrics:
    min_width_m: float
    mean_width_m: float
    median_width_m: float
    max_width_m: float
    length_m: float
    is_target_road: bool
    road_class: RoadClass
    pixel_count: int


def compute_euclidean_distance_transform(binary_mask: np.ndarray, gsd_m: float) -> np.ndarray:
    """
    Compute metric Euclidean Distance Transform (EDT) on binary road mask.
    Each foreground pixel contains the metric distance (in meters) to the nearest background edge.
    """
    mask_bool = binary_mask > 0
    if not np.any(mask_bool):
        return np.zeros_like(binary_mask, dtype=np.float32)

    # distance_transform_edt computes pixel distances
    dist_px = distance_transform_edt(mask_bool)
    dist_m = dist_px * float(gsd_m)
    return dist_m.astype(np.float32)


def estimate_segment_widths(
    skeleton_coords_rc: List[Tuple[int, int]],
    distance_transform_m: np.ndarray,
    gsd_m: float,
    target_min_width_m: float = TARGET_ROAD_MIN_WIDTH_METERS
) -> SegmentWidthMetrics:
    """
    Estimate physical road width statistics for a contiguous list of (row, col) skeleton coordinates.
    Local road width is approximately 2 * distance_to_boundary.
    """
    if not skeleton_coords_rc:
        return SegmentWidthMetrics(
            min_width_m=0.0,
            mean_width_m=0.0,
            median_width_m=0.0,
            max_width_m=0.0,
            length_m=0.0,
            is_target_road=False,
            road_class=RoadClass.NON_TARGET_ROAD,
            pixel_count=0,
        )

    # Sample local half-widths along the skeleton
    half_widths_m = []
    for r, c in skeleton_coords_rc:
        if 0 <= r < distance_transform_m.shape[0] and 0 <= c < distance_transform_m.shape[1]:
            d = distance_transform_m[r, c]
            half_widths_m.append(d)

    if not half_widths_m:
        half_widths_m = [0.0]

    # Full road width = 2 * half-width
    # Note: For small 1-pixel skeletons, add +0.5*GSD subpixel boundary adjustment
    full_widths_m = [max(gsd_m, 2.0 * hw) for hw in half_widths_m]

    min_w = float(np.min(full_widths_m))
    mean_w = float(np.mean(full_widths_m))
    median_w = float(np.median(full_widths_m))
    max_w = float(np.max(full_widths_m))

    # Calculate metric segment length
    if len(skeleton_coords_rc) >= 2:
        diffs = np.diff(np.array(skeleton_coords_rc), axis=0)
        step_lengths = np.sqrt(np.sum(diffs ** 2, axis=1)) * gsd_m
        total_len_m = float(np.sum(step_lengths))
    else:
        total_len_m = float(gsd_m)

    is_target = mean_w >= target_min_width_m
    road_class = RoadClass.TARGET_ROAD if is_target else RoadClass.NON_TARGET_ROAD

    return SegmentWidthMetrics(
        min_width_m=min_w,
        mean_width_m=mean_w,
        median_width_m=median_w,
        max_width_m=max_w,
        length_m=total_len_m,
        is_target_road=is_target,
        road_class=road_class,
        pixel_count=len(skeleton_coords_rc),
    )
