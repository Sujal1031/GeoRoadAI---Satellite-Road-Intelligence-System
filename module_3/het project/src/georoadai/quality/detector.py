"""
Radiometric Quality Assessment and Multi-Layer Occlusion Masking Engine.
Computes cloud %, shadow %, NoData %, blur score, contrast, dynamic range,
and generates separate occlusion masks for clouds, shadows, and tree canopy.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import cv2
import numpy as np
import rasterio

from georoadai.core.types import OcclusionClass


@dataclass
class QualityReport:
    overall_quality: str  # "GOOD", "ACCEPTABLE", "POOR", "UNUSABLE"
    cloud_percentage: float
    shadow_percentage: float
    tree_canopy_percentage: float
    nodata_percentage: float
    blur_score: float  # Laplacian variance
    contrast: float
    brightness: float
    dynamic_range: float
    invalid_pixel_percentage: float
    is_usable: bool
    explanation: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def detect_clouds_rgb(rgb_img: np.ndarray, threshold: float = 0.35) -> np.ndarray:
    """
    Heuristic cloud detection for RGB imagery.
    Uses high brightness, low color saturation in HSV space, and high local reflectance.
    Returns:
        Binary cloud mask (uint8: 1 where cloud, 0 elsewhere)
    """
    # Normalize RGB to [0, 255] uint8
    if rgb_img.dtype != np.uint8:
        p2, p98 = np.percentile(rgb_img, (1, 99))
        if p98 > p2:
            norm = np.clip((rgb_img.astype(np.float32) - p2) / (p98 - p2) * 255.0, 0, 255).astype(np.uint8)
        else:
            norm = np.clip(rgb_img, 0, 255).astype(np.uint8)
    else:
        norm = rgb_img

    hsv = cv2.cvtColor(norm, cv2.COLOR_RGB2HSV)
    saturation = hsv[:, :, 1] / 255.0
    value = hsv[:, :, 2] / 255.0

    # Clouds have high value and low saturation
    cloud_mask = (value > 0.75) & (saturation < (1.0 - threshold))
    
    # Morphological filtering to eliminate isolated bright noise
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cloud_mask = cv2.morphologyEx(cloud_mask.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    cloud_mask = cv2.morphologyEx(cloud_mask, cv2.MORPH_CLOSE, kernel)
    return cloud_mask


def detect_shadows_rgb(rgb_img: np.ndarray, cloud_mask: np.ndarray, threshold: float = 0.30) -> np.ndarray:
    """
    Heuristic shadow detection for RGB imagery.
    Uses luminance thresholding in LAB/HSV space and hue ratioing.
    Returns:
        Binary shadow mask (uint8: 1 where shadow, 0 elsewhere)
    """
    if rgb_img.dtype != np.uint8:
        p2, p98 = np.percentile(rgb_img, (1, 99))
        if p98 > p2:
            norm = np.clip((rgb_img.astype(np.float32) - p2) / (p98 - p2) * 255.0, 0, 255).astype(np.uint8)
        else:
            norm = np.clip(rgb_img, 0, 255).astype(np.uint8)
    else:
        norm = rgb_img

    lab = cv2.cvtColor(norm, cv2.COLOR_RGB2LAB)
    l_channel = lab[:, :, 0] / 255.0

    # Shadow regions have low luminance and are outside cloud areas
    l_thresh = np.percentile(l_channel, 20) * (1.0 + threshold)
    shadow_mask = (l_channel < min(0.28, l_thresh)) & (cloud_mask == 0)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    shadow_mask = cv2.morphologyEx(shadow_mask.astype(np.uint8), cv2.MORPH_OPEN, kernel)
    return shadow_mask


def detect_vegetation_canopy(raster_arr: np.ndarray) -> np.ndarray:
    """
    Detect dense vegetation/tree canopy occlusion.
    Uses NDVI if NIR band (Band 4) is present, or Excess Green Index (2G - R - B) for RGB.
    Returns:
        Binary tree canopy mask (uint8: 1 where vegetation, 0 elsewhere)
    """
    c, h, w = raster_arr.shape
    if c >= 4:
        # Band 1: Red (or Blue), Band 4: NIR
        # Standard satellite layout: Band 1=R, Band 2=G, Band 3=B, Band 4=NIR
        red = raster_arr[0].astype(np.float32)
        nir = raster_arr[3].astype(np.float32)
        denom = (nir + red)
        denom[denom == 0] = 1e-5
        ndvi = (nir - red) / denom
        veg_mask = (ndvi > 0.45).astype(np.uint8)
    elif c >= 3:
        r = raster_arr[0].astype(np.float32)
        g = raster_arr[1].astype(np.float32)
        b = raster_arr[2].astype(np.float32)
        total = (r + g + b)
        total[total == 0] = 1e-5
        # Excess Green Index
        exg = (2.0 * g - r - b) / total
        veg_mask = (exg > 0.20).astype(np.uint8)
    else:
        veg_mask = np.zeros((h, w), dtype=np.uint8)

    return veg_mask


def assess_image_quality(
    raster_path: Union[str, Path],
    output_dir: Optional[Union[str, Path]] = None,
    tag: str = "image"
) -> Tuple[QualityReport, np.ndarray, np.ndarray, np.ndarray]:
    """
    Perform a complete image quality audit and generate cloud, shadow, and occlusion masks.
    """
    with rasterio.open(raster_path) as src:
        arr = src.read()
        profile = src.profile.copy()
        nodata_val = src.nodata

    c, h, w = arr.shape
    total_pixels = float(h * w)

    # 1. NoData & Invalid Pixels
    if nodata_val is not None:
        nodata_mask = np.any(arr == nodata_val, axis=0) | np.all(arr == 0, axis=0)
    else:
        nodata_mask = np.all(arr == 0, axis=0)
    nodata_pct = float(np.sum(nodata_mask) / total_pixels * 100.0)

    # 2. Extract RGB
    if c >= 3:
        rgb = np.moveaxis(arr[:3], 0, -1)
    else:
        rgb = np.repeat(arr[0:1], 3, axis=0)
        rgb = np.moveaxis(rgb, 0, -1)

    # Convert to grayscale for metrics
    gray = cv2.cvtColor(rgb.astype(np.uint8) if rgb.dtype == np.uint8 else np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)

    # 3. Blur Score (Laplacian variance)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # 4. Contrast, Brightness & Dynamic Range
    valid_pixels = gray[~nodata_mask]
    if len(valid_pixels) > 0:
        brightness = float(np.mean(valid_pixels))
        contrast = float(np.std(valid_pixels))
        dynamic_range = float(np.max(valid_pixels) - np.min(valid_pixels))
    else:
        brightness = 0.0
        contrast = 0.0
        dynamic_range = 0.0

    # 5. Cloud, Shadow and Canopy Masks
    cloud_mask = detect_clouds_rgb(rgb)
    shadow_mask = detect_shadows_rgb(rgb, cloud_mask)
    canopy_mask = detect_vegetation_canopy(arr)

    cloud_pct = float(np.sum(cloud_mask) / total_pixels * 100.0)
    shadow_pct = float(np.sum(shadow_mask) / total_pixels * 100.0)
    canopy_pct = float(np.sum(canopy_mask) / total_pixels * 100.0)
    invalid_pct = float(np.sum(nodata_mask | (cloud_mask > 0)) / total_pixels * 100.0)

    # 6. Overall Quality Evaluation
    explanations = []
    if nodata_pct > 60.0:
        overall = "UNUSABLE"
        explanations.append(f"Severe NoData coverage ({nodata_pct:.1f}%).")
    elif cloud_pct > 40.0:
        overall = "POOR"
        explanations.append(f"High cloud contamination ({cloud_pct:.1f}%).")
    elif blur_score < 20.0:
        overall = "POOR"
        explanations.append(f"Severe optical blur (Laplacian score {blur_score:.1f} < 20).")
    elif cloud_pct > 15.0 or shadow_pct > 25.0:
        overall = "ACCEPTABLE"
        explanations.append(f"Moderate atmospheric interference (Clouds: {cloud_pct:.1f}%, Shadows: {shadow_pct:.1f}%).")
    else:
        overall = "GOOD"
        explanations.append("High radiometric clarity and sharp scene contrast.")

    report = QualityReport(
        overall_quality=overall,
        cloud_percentage=cloud_pct,
        shadow_percentage=shadow_pct,
        tree_canopy_percentage=canopy_pct,
        nodata_percentage=nodata_pct,
        blur_score=blur_score,
        contrast=contrast,
        brightness=brightness,
        dynamic_range=dynamic_range,
        invalid_pixel_percentage=invalid_pct,
        is_usable=(overall != "UNUSABLE"),
        explanation=" ".join(explanations),
    )

    # Save masks to disk if output dir is specified
    if output_dir is not None:
        out_d = Path(output_dir)
        out_d.mkdir(parents=True, exist_ok=True)

        mask_profile = profile.copy()
        mask_profile.update({
            "count": 1,
            "dtype": "uint8",
            "nodata": 255,
            "compress": "lzw",
        })

        # Save cloud mask
        cloud_file = out_d / f"cloud_{tag}.tif"
        with rasterio.open(cloud_file, "w", **mask_profile) as dst:
            dst.write(cloud_mask.astype(np.uint8), 1)

        # Save shadow mask
        shadow_file = out_d / f"shadow_{tag}.tif"
        with rasterio.open(shadow_file, "w", **mask_profile) as dst:
            dst.write(shadow_mask.astype(np.uint8), 1)

        # Save json report
        json_file = out_d / f"{tag}.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2)

    return report, cloud_mask, shadow_mask, canopy_mask
