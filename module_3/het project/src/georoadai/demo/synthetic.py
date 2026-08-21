"""
Synthetic Geospatial Demo Generator for GeoRoadAI.
Creates georeferenced bitemporal GeoTIFF pairs with known ground-truth roads,
widened segments, new extensions, and simulated cloud/shadow occlusions.

DEMO DATA — NOT AI ACCURACY VALIDATION
"""

from pathlib import Path
from typing import Tuple, Union
import cv2
import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import from_origin


def generate_synthetic_road_scene(
    output_dir: Union[str, Path],
    width: int = 512,
    height: int = 512,
    gsd_m: float = 0.50,
    epsg: int = 32610,  # UTM Zone 10N
) -> Tuple[Path, Path]:
    """
    Generate synthetic BEFORE and AFTER georeferenced GeoTIFF rasters with known road changes.
    """
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)

    # Affine transform at GSD = 0.5 m/px in UTM Zone 10N
    top_left_x = 550000.0
    top_left_y = 4180000.0
    transform = from_origin(top_left_x, top_left_y, gsd_m, gsd_m)
    crs = CRS.from_epsg(epsg)

    # Road widths in pixels
    # 8.0 m road -> 16 px at 0.5m GSD (Target Road)
    # 4.0 m road -> 8 px at 0.5m GSD (Non-Target Road)
    # 6.0 m road -> 12 px at 0.5m GSD
    # 10.0 m road -> 20 px at 0.5m GSD (Widened)
    target_width_px = int(round(8.0 / gsd_m))
    non_target_width_px = int(round(4.0 / gsd_m))
    orig_spur_width_px = int(round(6.0 / gsd_m))
    widened_spur_width_px = int(round(10.0 / gsd_m))

    # Background texture (soil / grass field reflectance: RGB ~ (85, 110, 70))
    rng = np.random.RandomState(42)
    bg_noise = rng.normal(0, 10, (height, width, 3)).astype(np.float32)

    bg_t1 = np.zeros((height, width, 3), dtype=np.float32)
    bg_t1[:, :, 0] = 85.0 + bg_noise[:, :, 0]   # R
    bg_t1[:, :, 1] = 115.0 + bg_noise[:, :, 1]  # G
    bg_t1[:, :, 2] = 65.0 + bg_noise[:, :, 2]   # B

    bg_t2 = bg_t1.copy() + rng.normal(0, 5, (height, width, 3)).astype(np.float32)

    # 1. DRAW BEFORE SCENE (T1)
    # Asphalt reflectance: RGB ~ (60, 60, 65)
    asphalt_color = np.array([60.0, 60.0, 65.0], dtype=np.float32)
    dirt_color = np.array([140.0, 120.0, 90.0], dtype=np.float32)

    # A) Main Horizontal Arterial (Target Road: 8.0m = 16px)
    cv2.line(bg_t1, (20, 200), (width - 20, 200), asphalt_color.tolist(), thickness=target_width_px)

    # B) Existing Spur to be widened (6.0m = 12px)
    cv2.line(bg_t1, (250, 200), (250, 450), asphalt_color.tolist(), thickness=orig_spur_width_px)

    # C) Narrow Dirt Lane (Non-Target Road: 4.0m = 8px)
    cv2.line(bg_t1, (50, 50), (450, 50), dirt_color.tolist(), thickness=non_target_width_px)

    # 2. DRAW AFTER SCENE (T2)
    # A) Main Horizontal Arterial (Unchanged: 8.0m)
    cv2.line(bg_t2, (20, 200), (width - 20, 200), asphalt_color.tolist(), thickness=target_width_px)

    # B) Widened Spur (Widened from 6.0m -> 10.0m = 20px)
    cv2.line(bg_t2, (250, 200), (250, 450), asphalt_color.tolist(), thickness=widened_spur_width_px)

    # C) Narrow Dirt Lane (Unchanged: 4.0m)
    cv2.line(bg_t2, (50, 50), (450, 50), dirt_color.tolist(), thickness=non_target_width_px)

    # D) BRAND NEW BYPASS ROAD (8.0m = 16px) - Starts at (250, 450) and diagonals to (450, 320)
    cv2.line(bg_t2, (250, 450), (450, 320), asphalt_color.tolist(), thickness=target_width_px)

    # E) Simulated Tree Canopy & Cloud Shadow in T2 (top-right corner)
    cv2.circle(bg_t2, (400, 100), 40, (230, 235, 240), thickness=-1)  # Cloud
    cv2.circle(bg_t2, (360, 140), 30, (30, 40, 25), thickness=-1)     # Shadow

    # Clip values to [0, 255] uint8
    img_t1 = np.clip(bg_t1, 0, 255).astype(np.uint8)
    img_t2 = np.clip(bg_t2, 0, 255).astype(np.uint8)

    # Write GeoTIFF files
    profile = {
        "driver": "GTiff",
        "dtype": "uint8",
        "count": 3,
        "width": width,
        "height": height,
        "crs": crs,
        "transform": transform,
        "compress": "lzw",
    }

    path_t1 = out_d / "before_demo.tif"
    with rasterio.open(path_t1, "w", **profile) as dst:
        for i in range(3):
            dst.write(img_t1[:, :, i], i + 1)
        dst.update_tags(ACQUISITION_DATE="2023-04-15T10:30:00Z", SATELLITE="WorldView-3", SENSOR="VNIR")

    path_t2 = out_d / "after_demo.tif"
    with rasterio.open(path_t2, "w", **profile) as dst:
        for i in range(3):
            dst.write(img_t2[:, :, i], i + 1)
        dst.update_tags(ACQUISITION_DATE="2025-05-20T11:15:00Z", SATELLITE="WorldView-3", SENSOR="VNIR")

    return path_t1, path_t2
