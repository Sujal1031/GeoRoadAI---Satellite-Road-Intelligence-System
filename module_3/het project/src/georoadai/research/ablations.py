"""
Scientific Ablation Matrix Engine for GeoRoadAI.
Evaluates the marginal utility of each core architectural component:
1. Occlusion Masking vs. Naive Difference
2. Topology Width Gating vs. Raw Area Thresholding
3. Symmetric Enhancement vs. Raw Input
"""

from typing import Dict, Any
import geopandas as gpd
from georoadai.change.detector import detect_road_changes


def run_ablation_occlusion_shield(
    roads_before_gdf: gpd.GeoDataFrame,
    roads_after_gdf: gpd.GeoDataFrame,
    cloud_mask_after_path=None,
    shadow_mask_after_path=None
) -> Dict[str, Any]:
    """
    Compare change detection results WITH and WITHOUT occlusion masking.
    Demonstrates reduction in false-positive road removal alarms.
    """
    # 1. With Occlusion Shield
    _, summary_with_shield = detect_road_changes(
        roads_before_gdf,
        roads_after_gdf,
        cloud_mask_after_path=cloud_mask_after_path,
        shadow_mask_after_path=shadow_mask_after_path
    )

    # 2. Without Occlusion Shield (Naive)
    _, summary_naive = detect_road_changes(
        roads_before_gdf,
        roads_after_gdf,
        cloud_mask_after_path=None,
        shadow_mask_after_path=None
    )

    false_removals_prevented = max(0.0, summary_naive.removed_roads_length_km - summary_with_shield.removed_roads_length_km)

    return {
        "with_occlusion_shield": {
            "removed_roads_length_km": summary_with_shield.removed_roads_length_km,
            "occluded_length_km": summary_with_shield.occluded_length_km,
            "uncertain_length_km": summary_with_shield.uncertain_length_km,
        },
        "naive_no_shield": {
            "removed_roads_length_km": summary_naive.removed_roads_length_km,
            "occluded_length_km": 0.0,
            "uncertain_length_km": 0.0,
        },
        "false_removal_alarms_prevented_km": round(false_removals_prevented, 3)
    }
