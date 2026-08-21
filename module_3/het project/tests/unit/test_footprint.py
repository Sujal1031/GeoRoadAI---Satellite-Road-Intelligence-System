"""
Unit tests for geographic footprint intersection and NoCommonAOIError handling.
"""

import pytest
from georoadai.core.metadata import RasterMetadata
from georoadai.core.types import BoundingBox, FeasibilityCategory, GSDResult, GSDSource, MetadataStatus
from georoadai.harmonization.footprint import NoCommonAOIError, compute_footprint_intersection


def create_dummy_metadata(bounds: BoundingBox, epsg: int = 32610, filename: str = "test.tif") -> RasterMetadata:
    gsd = GSDResult(
        gsd_x_m=0.5,
        gsd_y_m=0.5,
        average_gsd_m=0.5,
        pixel_ground_area_m2=0.25,
        source=GSDSource.DIRECT_METADATA,
        road_pixels_x=12.2,
        road_pixels_y=12.2,
        road_pixels_average=12.2,
        feasibility=FeasibilityCategory.VERY_GOOD,
    )
    return RasterMetadata(
        filepath=f"/tmp/{filename}",
        filename=filename,
        width=1000,
        height=1000,
        bands=3,
        dtype="uint8",
        bit_depth=8,
        crs_epsg=epsg,
        crs_wkt=None,
        is_geographic=False,
        affine_transform=(0.5, 0.0, bounds.min_x, 0.0, -0.5, bounds.max_y),
        bounds=bounds,
        center_coords=((bounds.min_x + bounds.max_x) / 2.0, (bounds.min_y + bounds.max_y) / 2.0),
        nodata=None,
        pixel_size_x=0.5,
        pixel_size_y=0.5,
        image_area_km2=0.25,
        gsd=gsd,
        acquisition_date="2023-01-01",
        satellite="WV3",
        sensor="VNIR",
        sun_elevation_deg=45.0,
        sun_azimuth_deg=120.0,
        off_nadir_angle_deg=10.0,
        cloud_coverage_percent=0.0,
        processing_level="L2A",
        provenance_tags={"crs": MetadataStatus.AVAILABLE},
    )


def test_footprint_overlap_success():
    """Test overlapping footprints."""
    b1 = BoundingBox(min_x=500000, min_y=4000000, max_x=501000, max_y=4001000)
    b2 = BoundingBox(min_x=500500, min_y=4000500, max_x=501500, max_y=4001500)
    
    m1 = create_dummy_metadata(b1, filename="before.tif")
    m2 = create_dummy_metadata(b2, filename="after.tif")
    
    inter = compute_footprint_intersection(m1, m2)
    assert inter.has_valid_overlap is True
    assert inter.intersection_area_km2 > 0.0


def test_footprint_no_overlap_raises_error():
    """Test completely disjoint footprints raise NoCommonAOIError."""
    b1 = BoundingBox(min_x=500000, min_y=4000000, max_x=501000, max_y=4001000)
    b2 = BoundingBox(min_x=600000, min_y=5000000, max_x=601000, max_y=5001000)
    
    m1 = create_dummy_metadata(b1, filename="before.tif")
    m2 = create_dummy_metadata(b2, filename="after.tif")
    
    with pytest.raises(NoCommonAOIError):
        compute_footprint_intersection(m1, m2)
