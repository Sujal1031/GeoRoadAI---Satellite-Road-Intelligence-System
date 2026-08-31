"""
Unit tests for road change classification and cloud/occlusion safety rules.
"""

import geopandas as gpd
from shapely.geometry import LineString
from georoadai.change.detector import detect_road_changes
from georoadai.core.types import ChangeType


def test_new_road_detection():
    """Verify newly constructed road in T2 is classified as NEW_ROAD."""
    # Before has horizontal road
    r_before = gpd.GeoDataFrame([
        {"road_id": "R1", "geometry": LineString([(0, 100), (500, 100)]), "length_m": 500.0, "mean_width_m": 8.0, "is_target_road": True}
    ], crs="EPSG:32610")

    # After has horizontal road + new vertical road
    r_after = gpd.GeoDataFrame([
        {"road_id": "R1", "geometry": LineString([(0, 100), (500, 100)]), "length_m": 500.0, "mean_width_m": 8.0, "is_target_road": True},
        {"road_id": "R2", "geometry": LineString([(250, 100), (250, 400)]), "length_m": 300.0, "mean_width_m": 8.0, "is_target_road": True}
    ], crs="EPSG:32610")

    gdf_chg, summary = detect_road_changes(r_before, r_after)

    new_roads = gdf_chg[gdf_chg["change_type"] == ChangeType.NEW_ROAD.value]
    assert len(new_roads) >= 1
    assert summary.new_roads_length_km > 0.0


def test_widened_road_detection():
    """Verify road widening delta is classified as ROAD_WIDENING."""
    r_before = gpd.GeoDataFrame([
        {"road_id": "R1", "geometry": LineString([(0, 100), (500, 100)]), "length_m": 500.0, "mean_width_m": 6.0, "is_target_road": False}
    ], crs="EPSG:32610")

    # After widened to 10.0m (+4.0m delta >= 1.5m threshold)
    r_after = gpd.GeoDataFrame([
        {"road_id": "R1", "geometry": LineString([(0, 100), (500, 100)]), "length_m": 500.0, "mean_width_m": 10.0, "is_target_road": True}
    ], crs="EPSG:32610")

    gdf_chg, summary = detect_road_changes(r_before, r_after, min_widening_delta_m=1.5)

    widened = gdf_chg[gdf_chg["change_type"] == ChangeType.ROAD_WIDENING.value]
    assert len(widened) == 1
    assert widened.iloc[0]["width_delta_m"] >= 3.5
