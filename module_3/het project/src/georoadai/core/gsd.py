"""
Exact Ground Sample Distance (GSD) calculation and Target Road Feasibility Engine.
Calculates ground metric resolution from raster georeferencing and assesses
the physical resolvability of roads >= 6.096 meters (20 feet).
"""

import math
from typing import Optional, Tuple
from pyproj import CRS

from georoadai.core.types import (
    TARGET_ROAD_MIN_WIDTH_METERS,
    FeasibilityCategory,
    GSDResult,
    GSDSource,
)
from georoadai.core.crs import degrees_to_meters_at_lat, parse_crs_to_pyproj


def classify_road_feasibility(road_pixels: float) -> Tuple[FeasibilityCategory, str]:
    """
    Classify the engineering feasibility of detecting and delineating a 6.096 m road
    based on the number of pixels spanning its physical width.
    
    Returns:
        Tuple of (FeasibilityCategory, confidence_explanation_string)
    """
    if road_pixels < 1.0:
        return (
            FeasibilityCategory.VERY_POOR,
            "VERY LOW CONFIDENCE: Sub-pixel regime (< 1.0 px). Road width is smaller than 1 pixel; "
            "physical boundary delineation is mathematically unresolvable."
        )
    elif road_pixels < 2.0:
        return (
            FeasibilityCategory.POOR,
            "VERY LOW CONFIDENCE: Nyquist criterion violated (1.0 - 2.0 px). High aliasing risk; "
            "road width error will exceed +/- 50%."
        )
    elif road_pixels < 4.0:
        return (
            FeasibilityCategory.DIFFICULT,
            "LOW CONFIDENCE: Marginal resolution (2.0 - 4.0 px). Centerline may be detectable, "
            "but width measurements will carry high boundary uncertainty."
        )
    elif road_pixels < 7.0:
        return (
            FeasibilityCategory.POTENTIALLY_DETECTABLE,
            "MODERATE CONFIDENCE: Sufficient resolution (4.0 - 7.0 px). Road is resolvable; "
            "width accuracy estimated within +/- 15-25%."
        )
    elif road_pixels < 12.0:
        return (
            FeasibilityCategory.GOOD,
            "GOOD CONFIDENCE: High resolution (7.0 - 12.0 px). Crisp road boundaries; "
            "reliable width and topological centerline extraction."
        )
    elif road_pixels < 20.0:
        return (
            FeasibilityCategory.VERY_GOOD,
            "VERY GOOD CONFIDENCE: Very high resolution (12.0 - 20.0 px). Sub-meter shoulder "
            "localization and high-fidelity change tracking."
        )
    else:
        return (
            FeasibilityCategory.EXCELLENT,
            "EXCELLENT CONFIDENCE: Photogrammetric grade (>= 20.0 px). Highly accurate road surface "
            "delineation, width classification, and change detection."
        )


def calculate_gsd(
    affine_transform: Tuple[float, float, float, float, float, float],
    crs_input: Optional[any],
    centroid_lat: Optional[float] = None,
    target_road_width_m: float = TARGET_ROAD_MIN_WIDTH_METERS
) -> GSDResult:
    """
    Calculate exact Ground Sample Distance (GSD) in meters from affine transform and CRS.
    
    Affine transform tuple format: (a, b, c, d, e, f)
    where:
        x_geo = a * col + b * row + c
        y_geo = d * col + e * row + f
        
    Handles:
        1. Projected CRS (coordinates in meters) -> Pythagorean transform vector magnitude.
        2. Geographic CRS (coordinates in degrees) -> WGS84 geodesic metric conversion at centroid latitude.
    """
    a, b, c, d, e, f = affine_transform
    
    raw_res_x = math.sqrt(a ** 2 + d ** 2)
    raw_res_y = math.sqrt(b ** 2 + e ** 2)
    
    crs = parse_crs_to_pyproj(crs_input)
    is_geographic = crs.is_geographic if crs is not None else False
    
    if is_geographic:
        # Determine reference latitude (default to equator 0.0 if not provided)
        ref_lat = centroid_lat if centroid_lat is not None else (f + (e * 500.0) if abs(f) <= 90.0 else 0.0)
        # Constrain latitude to [-89.0, 89.0] for ellipsoidal stability
        ref_lat = max(-89.0, min(89.0, ref_lat))
        
        gsd_x_m, gsd_y_m = degrees_to_meters_at_lat(raw_res_x, raw_res_y, ref_lat)
        source = GSDSource.DERIVED_FROM_TRANSFORM
    else:
        # Assumed projected metric CRS
        gsd_x_m = raw_res_x
        gsd_y_m = raw_res_y
        source = GSDSource.DIRECT_METADATA if crs is not None else GSDSource.ESTIMATED
    
    # Calculate averages and areas
    avg_gsd_m = (gsd_x_m + gsd_y_m) / 2.0
    pixel_area_m2 = gsd_x_m * gsd_y_m
    
    # Calculate road pixels across target width
    road_px_x = target_road_width_m / gsd_x_m if gsd_x_m > 0 else 0.0
    road_px_y = target_road_width_m / gsd_y_m if gsd_y_m > 0 else 0.0
    road_px_avg = target_road_width_m / avg_gsd_m if avg_gsd_m > 0 else 0.0
    
    feasibility, _ = classify_road_feasibility(road_px_avg)
    
    return GSDResult(
        gsd_x_m=float(gsd_x_m),
        gsd_y_m=float(gsd_y_m),
        average_gsd_m=float(avg_gsd_m),
        pixel_ground_area_m2=float(pixel_area_m2),
        source=source,
        road_pixels_x=float(road_px_x),
        road_pixels_y=float(road_px_y),
        road_pixels_average=float(road_px_avg),
        feasibility=feasibility,
    )
