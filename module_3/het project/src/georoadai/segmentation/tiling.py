"""
Large Image Windowed Tiling and Gaussian Spline Stitching Engine.
Processes massive rasters (8K x 8K, 20K x 20K) without out-of-memory errors
using overlap-aware sliding windows and Gaussian boundary blending.
"""

from pathlib import Path
from typing import Optional, Tuple, Union
import cv2
import numpy as np
import rasterio
from rasterio.windows import Window
from scipy.ndimage import binary_fill_holes
from tqdm import tqdm

from georoadai.segmentation.model_adapter import BaseRoadSegmenter


def generate_2d_gaussian_window(tile_size: int, sigma_scale: float = 0.25) -> np.ndarray:
    """
    Generate a 2D circularly symmetric Gaussian weighting window to prevent
    visible seam lines and border artifacts during overlap stitching.
    """
    sigma = tile_size * sigma_scale
    center = (tile_size - 1) / 2.0
    y, x = np.ogrid[0:tile_size, 0:tile_size]
    dist_sq = (x - center) ** 2 + (y - center) ** 2
    weight = np.exp(-dist_sq / (2.0 * sigma ** 2))
    # Normalize weight to [0.01, 1.0]
    weight = np.clip(weight, 0.01, 1.0)
    return weight.astype(np.float32)


def clean_binary_road_mask(
    binary_mask: np.ndarray,
    min_component_size_px: int = 50,
    close_kernel_size: int = 5,
    open_kernel_size: int = 3
) -> np.ndarray:
    """
    Apply morphological post-processing to clean up raw road segmentation masks.
    - Fills small interior road holes
    - Closes small pavement gaps and cracks
    - Removes isolated speckle noise
    """
    mask_u8 = (binary_mask > 0).astype(np.uint8)

    # 1. Morphological closing to bridge small pavement breaks
    if close_kernel_size > 1:
        kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_kernel_size, close_kernel_size))
        mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, kernel_close)

    # 2. Hole filling inside continuous road surfaces
    mask_filled = binary_fill_holes(mask_u8).astype(np.uint8)

    # 3. Morphological opening to detach thin background noise
    if open_kernel_size > 1:
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_kernel_size, open_kernel_size))
        mask_cleaned = cv2.morphologyEx(mask_filled, cv2.MORPH_OPEN, kernel_open)
    else:
        mask_cleaned = mask_filled

    # 4. Filter connected components smaller than min_component_size_px
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask_cleaned, connectivity=8)
    final_mask = np.zeros_like(mask_cleaned)
    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        if area >= min_component_size_px:
            final_mask[labels == i] = 1

    return final_mask


def segment_large_raster(
    input_raster_path: Union[str, Path],
    output_dir: Union[str, Path],
    segmenter: BaseRoadSegmenter,
    tile_size: int = 512,
    overlap: int = 128,
    prob_threshold: float = 0.50,
    tag: str = "before"
) -> Tuple[Path, Path, Path]:
    """
    Stream and segment a large GeoTIFF using overlapped windows and Gaussian spline stitching.
    
    Saves:
        1. raw_probability.tif
        2. binary_mask.tif
        3. clean_mask.tif
    """
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)

    stride = max(32, tile_size - overlap)
    gaussian_weight = generate_2d_gaussian_window(tile_size)

    with rasterio.open(input_raster_path) as src:
        h = src.height
        w = src.width
        bands = src.count
        profile = src.profile.copy()

        # Initialize accumulators
        prob_accumulator = np.zeros((h, w), dtype=np.float32)
        weight_accumulator = np.zeros((h, w), dtype=np.float32)

        # Generate tile coordinates
        y_steps = list(range(0, h, stride))
        x_steps = list(range(0, w, stride))

        # Adjust last steps to cover edges exactly
        if y_steps[-1] + tile_size < h:
            y_steps.append(max(0, h - tile_size))
        if x_steps[-1] + tile_size < w:
            x_steps.append(max(0, w - tile_size))

        total_tiles = len(y_steps) * len(x_steps)
        with tqdm(total=total_tiles, desc=f"Segmenting {Path(input_raster_path).name}", unit="tile") as pbar:
            for y in y_steps:
                for x in x_steps:
                    window_h = min(tile_size, h - y)
                    window_w = min(tile_size, w - x)
                    win = Window(col_off=x, row_off=y, width=window_w, height=window_h)

                    patch = src.read(window=win)  # (C, H, W)
                    
                    # Format to (H, W, C)
                    if bands >= 3:
                        rgb_patch = np.moveaxis(patch[:3], 0, -1)
                    else:
                        rgb_patch = np.repeat(patch[0:1], 3, axis=0)
                        rgb_patch = np.moveaxis(rgb_patch, 0, -1)

                    # Pad to exact tile_size if along raster edge
                    if window_h < tile_size or window_w < tile_size:
                        padded_patch = np.zeros((tile_size, tile_size, 3), dtype=rgb_patch.dtype)
                        padded_patch[:window_h, :window_w] = rgb_patch
                        patch_prob = segmenter.predict_patch(padded_patch)[:window_h, :window_w]
                        patch_weight = gaussian_weight[:window_h, :window_w]
                    else:
                        patch_prob = segmenter.predict_patch(rgb_patch)
                        patch_weight = gaussian_weight

                    prob_accumulator[y : y + window_h, x : x + window_w] += patch_prob * patch_weight
                    weight_accumulator[y : y + window_h, x : x + window_w] += patch_weight
                    pbar.update(1)

        # Normalize probability map
        weight_accumulator[weight_accumulator == 0] = 1.0
        final_prob = np.clip(prob_accumulator / weight_accumulator, 0.0, 1.0)

    # Generate binary mask & clean mask
    raw_binary = (final_prob >= prob_threshold).astype(np.uint8)
    clean_binary = clean_binary_road_mask(raw_binary)

    # Save output rasters
    prob_profile = profile.copy()
    prob_profile.update({"count": 1, "dtype": "float32", "nodata": None, "compress": "lzw"})
    prob_path = out_d / f"{tag}_probability.tif"
    with rasterio.open(prob_path, "w", **prob_profile) as dst:
        dst.write(final_prob.astype(np.float32), 1)

    mask_profile = profile.copy()
    mask_profile.update({"count": 1, "dtype": "uint8", "nodata": 255, "compress": "lzw"})

    raw_mask_path = out_d / f"{tag}_raw_mask.tif"
    with rasterio.open(raw_mask_path, "w", **mask_profile) as dst:
        dst.write(raw_binary, 1)

    clean_mask_path = out_d / f"{tag}_mask.tif"
    with rasterio.open(clean_mask_path, "w", **mask_profile) as dst:
        dst.write(clean_binary, 1)

    return prob_path, raw_mask_path, clean_mask_path
