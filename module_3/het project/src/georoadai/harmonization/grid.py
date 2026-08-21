"""
Common Analysis Grid (CAG) Constructor and Raster Harmonization Engine.
Constructs a unified, georeferenced pixel grid and resamples heterogeneous
BEFORE and AFTER acquisitions to identical spatial bounds and GSD.
"""

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Optional, Tuple, Union
import numpy as np

import rasterio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

from georoadai.core.types import BoundingBox
from georoadai.core.metadata import RasterMetadata
from georoadai.harmonization.footprint import FootprintIntersection


@dataclass
class CommonAnalysisGrid:
    target_epsg: int
    target_crs: CRS
    target_gsd_m: float
    bounds: BoundingBox
    width: int
    height: int
    transform: rasterio.Affine


def create_common_analysis_grid(
    intersection: FootprintIntersection,
    before_meta: RasterMetadata,
    after_meta: RasterMetadata,
    force_gsd_m: Optional[float] = None,
) -> CommonAnalysisGrid:
    """
    Construct Common Analysis Grid (CAG) parameters from the footprint intersection.
    Target GSD defaults to max(GSD_before, GSD_after) to prevent artificial upsampling artifacts.
    """
    target_epsg = intersection.target_epsg
    target_crs = CRS.from_epsg(target_epsg)

    if force_gsd_m is not None:
        target_gsd = float(force_gsd_m)
    else:
        # Choose coarser GSD to ensure physical sampling validity
        target_gsd = float(max(before_meta.gsd.average_gsd_m, after_meta.gsd.average_gsd_m))

    # Calculate grid dimensions in pixels
    b = intersection.common_aoi_bounds
    width_m = b.max_x - b.min_x
    height_m = b.max_y - b.min_y

    width_px = max(16, int(math.ceil(width_m / target_gsd)))
    height_px = max(16, int(math.ceil(height_m / target_gsd)))

    # Adjust exact bounds to match integer pixels
    adjusted_max_x = b.min_x + (width_px * target_gsd)
    adjusted_max_y = b.min_y + (height_px * target_gsd)
    adjusted_bounds = BoundingBox(min_x=b.min_x, min_y=b.min_y, max_x=adjusted_max_x, max_y=adjusted_max_y)

    transform = from_bounds(
        adjusted_bounds.min_x,
        adjusted_bounds.min_y,
        adjusted_bounds.max_x,
        adjusted_bounds.max_y,
        width_px,
        height_px
    )

    return CommonAnalysisGrid(
        target_epsg=target_epsg,
        target_crs=target_crs,
        target_gsd_m=target_gsd,
        bounds=adjusted_bounds,
        width=width_px,
        height=height_px,
        transform=transform,
    )


def reproject_raster_to_grid(
    input_path: Union[str, Path],
    output_path: Union[str, Path],
    grid: CommonAnalysisGrid,
    resampling_method: str = "average",
) -> Path:
    """
    Reproject and resample an input raster onto the exact Common Analysis Grid.
    """
    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    resampling_map = {
        "nearest": Resampling.nearest,
        "bilinear": Resampling.bilinear,
        "cubic": Resampling.cubic,
        "lanczos": Resampling.lanczos,
        "average": Resampling.average,
    }
    resampling_enum = resampling_map.get(resampling_method.lower(), Resampling.average)

    with rasterio.open(input_path) as src:
        src_profile = src.profile.copy()
        
        # Prepare destination profile
        dst_profile = src_profile.copy()
        dst_profile.update({
            "crs": grid.target_crs,
            "transform": grid.transform,
            "width": grid.width,
            "height": grid.height,
            "driver": "GTiff",
            "tiled": True,
            "blockxsize": min(512, grid.width),
            "blockysize": min(512, grid.height),
            "compress": "lzw",
        })

        with rasterio.open(out_p, "w", **dst_profile) as dst:
            for band_idx in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, band_idx),
                    destination=rasterio.band(dst, band_idx),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=grid.transform,
                    dst_crs=grid.target_crs,
                    resampling=resampling_enum,
                )

    return out_p
