"""
Unit tests for GSD calculations and 20-ft road feasibility evaluation.
"""

from georoadai.core.gsd import calculate_gsd, classify_road_feasibility
from georoadai.core.types import FeasibilityCategory, GSDSource


def test_gsd_projected_utm():
    """Test metric GSD calculation for a projected UTM raster."""
    # 0.5m affine transform: (0.5, 0, 500000, 0, -0.5, 4000000)
    affine = (0.5, 0.0, 500000.0, 0.0, -0.5, 4000000.0)
    gsd_res = calculate_gsd(affine, crs_input="EPSG:32610")

    assert abs(gsd_res.gsd_x_m - 0.5) < 1e-4
    assert abs(gsd_res.gsd_y_m - 0.5) < 1e-4
    assert abs(gsd_res.average_gsd_m - 0.5) < 1e-4
    # 6.096 m road at 0.5m GSD should span ~12.19 pixels
    assert abs(gsd_res.road_pixels_average - 12.192) < 0.01
    assert gsd_res.feasibility == FeasibilityCategory.VERY_GOOD


def test_gsd_geographic_wgs84():
    """Test metric GSD calculation for geographic WGS84 degree raster."""
    # ~0.0000045 degrees is ~0.5m at latitude 37.7 degrees
    affine = (0.0000045, 0.0, -122.4, 0.0, -0.0000045, 37.7)
    gsd_res = calculate_gsd(affine, crs_input="EPSG:4326", centroid_lat=37.7)

    assert gsd_res.source == GSDSource.DERIVED_FROM_TRANSFORM
    assert gsd_res.average_gsd_m > 0.1
    assert gsd_res.average_gsd_m < 2.0


def test_feasibility_categories():
    """Verify resolution categorization thresholds."""
    f_subpixel, _ = classify_road_feasibility(0.5)
    assert f_subpixel == FeasibilityCategory.VERY_POOR

    f_poor, _ = classify_road_feasibility(1.5)
    assert f_poor == FeasibilityCategory.POOR

    f_diff, _ = classify_road_feasibility(3.0)
    assert f_diff == FeasibilityCategory.DIFFICULT

    f_good, _ = classify_road_feasibility(10.0)
    assert f_good == FeasibilityCategory.GOOD

    f_photogrammetric, _ = classify_road_feasibility(25.0)
    assert f_photogrammetric == FeasibilityCategory.EXCELLENT
