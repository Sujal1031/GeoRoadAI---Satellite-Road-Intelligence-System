"""
Topology-Preserving Skeletonization and Medial Axis Extraction Engine.
Extracts 1-pixel-wide road centerlines while preserving network connectivity.
"""

from typing import List, Tuple
import cv2
import numpy as np
from skimage.morphology import skeletonize as ski_skeletonize


def extract_road_skeleton(binary_mask: np.ndarray) -> np.ndarray:
    """
    Extract 1-pixel wide medial axis skeleton from a binary road mask.
    Returns:
        Binary skeleton mask (uint8: 1 on centerline, 0 elsewhere)
    """
    bool_mask = binary_mask > 0
    if not np.any(bool_mask):
        return np.zeros_like(binary_mask, dtype=np.uint8)

    # Use scikit-image Lee topology-preserving thinning
    skeleton = ski_skeletonize(bool_mask, method="lee")
    return skeleton.astype(np.uint8)


def find_skeleton_junctions_and_endpoints(skeleton_mask: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Identify topological junctions (degree >= 3) and endpoints (degree == 1) on the skeleton.
    Uses 8-neighbor connectivity kernel.
    """
    skel = (skeleton_mask > 0).astype(np.uint8)
    # 3x3 neighbor convolution kernel
    kernel = np.array([
        [1, 1, 1],
        [1, 0, 1],
        [1, 1, 1]
    ], dtype=np.uint8)

    neighbor_count = cv2.filter2D(skel, -1, kernel, borderType=cv2.BORDER_CONSTANT)
    neighbor_count = neighbor_count * skel

    endpoints = (neighbor_count == 1).astype(np.uint8)
    junctions = (neighbor_count >= 3).astype(np.uint8)
    return endpoints, junctions
