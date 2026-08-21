"""
Footprint Intersection and Area of Interest (AOI) Engine for GeoRoadAI.
Computes geographic bounds, vector footprints, spatial intersections,
and rejects non-overlapping acquisitions with NO_COMMON_AOI.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import Polygon, box, mapping
from shapely.ops import transform as shapely_transform

from georoadai.core.types import BoundingBox
from georoadai.core.metadata import RasterMetadata
from georoadai.core.crs import get_utm_epsg_from_lon_lat, parse_crs_to_pyproj


class NoCommonAOIError(Exception):
    """Raised when BEFORE and AFTER acquisitions have no geographic intersection."""
    pass


@dataclass
class FootprintIntersection:
    target_epsg: int
    common_aoi_bounds: BoundingBox
    intersection_polygon: Polygon
    intersection_area_km2: float
    before_area_km2: float
    after_area_km2: float
    overlap_ratio_before: float
    overlap_ratio_after: float
    has_valid_overlap: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_epsg": self.target_epsg,
            "common_aoi_bounds": {
                "min_x": self.common_aoi_bounds.min_x,
                "min_y": self.common_aoi_bounds.min_y,
                "max_x": self.common_aoi_bounds.max_x,
                "max_y": self.common_aoi_bounds.max_y,
            },
            "intersection_area_km2": self.intersection_area_km2,
            "before_area_km2": self.before_area_km2,
            "after_area_km2": self.after_area_km2,
            "overlap_ratio_before": self.overlap_ratio_before,
            "overlap_ratio_after": self.overlap_ratio_after,
            "has_valid_overlap": self.has_valid_overlap,
            "geojson": mapping(self.intersection_polygon),
        }


def raster_bounds_to_polygon(metadata: RasterMetadata) -> Polygon:
    """Convert raster metadata bounds to a Shapely Polygon in its native CRS."""
    b = metadata.bounds
    return box(b.min_x, b.min_y, b.max_x, b.max_y)


def compute_footprint_intersection(
    before_meta: RasterMetadata,
    after_meta: RasterMetadata,
    target_crs_epsg: Optional[int] = None,
    min_overlap_ratio: float = 0.01,
) -> FootprintIntersection:
    """
    Compute geographic intersection between BEFORE and AFTER images.
    Reprojects both to a common projected metric CRS (auto UTM if not provided)
    and verifies that overlapping footprint exists.
    """
    # 1. Determine common target metric CRS
    if target_crs_epsg is None:
        # Determine from centroid longitude / latitude
        center_x, center_y = before_meta.center_coords
        if before_meta.is_geographic:
            target_epsg = get_utm_epsg_from_lon_lat(center_x, center_y)
        else:
            # Native is projected, check if valid UTM or EPSG
            target_epsg = before_meta.crs_epsg if before_meta.crs_epsg is not None else 3857
    else:
        target_epsg = target_crs_epsg

    target_crs = parse_crs_to_pyproj(target_epsg)

    # 2. Build transformers for Before and After into Target CRS
    crs_before = parse_crs_to_pyproj(before_meta.crs_epsg or before_meta.crs_wkt or "EPSG:4326")
    crs_after = parse_crs_to_pyproj(after_meta.crs_epsg or after_meta.crs_wkt or "EPSG:4326")

    trans_before = Transformer.from_crs(crs_before, target_crs, always_xy=True).transform
    trans_after = Transformer.from_crs(crs_after, target_crs, always_xy=True).transform

    poly_before_native = raster_bounds_to_polygon(before_meta)
    poly_after_native = raster_bounds_to_polygon(after_meta)

    poly_before_metric = shapely_transform(trans_before, poly_before_native)
    poly_after_metric = shapely_transform(trans_after, poly_after_native)

    # 3. Compute metric intersection
    intersection_poly = poly_before_metric.intersection(poly_after_metric)

    if intersection_poly.is_empty or intersection_poly.area <= 0:
        raise NoCommonAOIError(
            "NO_COMMON_AOI: The BEFORE and AFTER rasters have zero geographic intersection. "
            f"Before bounds (native {crs_before.to_epsg()}): {before_meta.bounds}, "
            f"After bounds (native {crs_after.to_epsg()}): {after_meta.bounds}."
        )

    area_intersect_m2 = intersection_poly.area
    area_before_m2 = poly_before_metric.area
    area_after_m2 = poly_after_metric.area

    overlap_ratio_b = area_intersect_m2 / max(area_before_m2, 1.0)
    overlap_ratio_a = area_intersect_m2 / max(area_after_m2, 1.0)

    if min(overlap_ratio_b, overlap_ratio_a) < min_overlap_ratio:
        raise NoCommonAOIError(
            f"NO_COMMON_AOI: Intersection overlap ratio ({min(overlap_ratio_b, overlap_ratio_a):.4f}) "
            f"is below the minimum required threshold ({min_overlap_ratio})."
        )

    # Intersection bounding box
    min_x, min_y, max_x, max_y = intersection_poly.bounds
    common_bounds = BoundingBox(min_x=min_x, min_y=min_y, max_x=max_x, max_y=max_y)

    return FootprintIntersection(
        target_epsg=target_epsg,
        common_aoi_bounds=common_bounds,
        intersection_polygon=intersection_poly,
        intersection_area_km2=area_intersect_m2 / 1e6,
        before_area_km2=area_before_m2 / 1e6,
        after_area_km2=area_after_m2 / 1e6,
        overlap_ratio_before=overlap_ratio_b,
        overlap_ratio_after=overlap_ratio_a,
        has_valid_overlap=True,
    )
