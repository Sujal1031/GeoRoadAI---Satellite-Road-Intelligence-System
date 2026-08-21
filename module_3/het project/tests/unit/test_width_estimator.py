"""
Unit tests for Euclidean Distance Transform and metric road width estimation.
"""

import numpy as np
from georoadai.geometry.width_estimator import compute_euclidean_distance_transform, estimate_segment_widths
from georoadai.core.types import RoadClass


def test_width_estimation_target_road():
    """
    Test width estimation on an exact horizontal road ribbon of width = 16 pixels at 0.5m GSD (= 8.0 meters).
    Should classify as TARGET_ROAD (>= 6.096m).
    """
    gsd_m = 0.50
    h, w = 100, 100
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # 16-pixel thick road between rows 42 and 58
    mask[42:58, :] = 1
    
    edt = compute_euclidean_distance_transform(mask, gsd_m)
    
    # Skeleton coordinates along row 50
    skel_rc = [(50, c) for c in range(10, 90)]
    
    metrics = estimate_segment_widths(skel_rc, edt, gsd_m, target_min_width_m=6.096)
    
    assert metrics.is_target_road is True
    assert metrics.road_class == RoadClass.TARGET_ROAD
    # Mean width should be approximately 8.0 meters (+/- 0.5m)
    assert abs(metrics.mean_width_m - 8.0) <= 0.60


def test_width_estimation_non_target_road():
    """
    Test width estimation on a narrow trail of width = 6 pixels at 0.5m GSD (= 3.0 meters).
    Should classify as NON_TARGET_ROAD (< 6.096m).
    """
    gsd_m = 0.50
    h, w = 100, 100
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # 6-pixel thick road between rows 47 and 53
    mask[47:53, :] = 1
    
    edt = compute_euclidean_distance_transform(mask, gsd_m)
    skel_rc = [(50, c) for c in range(10, 90)]
    
    metrics = estimate_segment_widths(skel_rc, edt, gsd_m, target_min_width_m=6.096)
    
    assert metrics.is_target_road is False
    assert metrics.road_class == RoadClass.NON_TARGET_ROAD
    assert metrics.mean_width_m < 6.096
