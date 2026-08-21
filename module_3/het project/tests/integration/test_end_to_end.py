"""
End-to-end integration test for GeoRoadAI pipeline on synthetic data.
"""

from pathlib import Path
from georoadai.demo.synthetic import generate_synthetic_road_scene
from georoadai.pipeline import run_georoad_analysis


def test_full_pipeline_synthetic(tmp_path: Path):
    """Run full pipeline on synthetic bitemporal GeoTIFFs."""
    input_dir = tmp_path / "inputs"
    output_dir = tmp_path / "results"
    
    t1_path, t2_path = generate_synthetic_road_scene(input_dir)
    
    summary_dict = run_georoad_analysis(
        before_path=t1_path,
        after_path=t2_path,
        output_dir=output_dir,
        threshold_width_m=6.096
    )

    # Verify expected files are created
    assert (output_dir / "metadata" / "before.json").exists()
    assert (output_dir / "metadata" / "after.json").exists()
    assert (output_dir / "alignment" / "aligned_before.tif").exists()
    assert (output_dir / "alignment" / "aligned_after.tif").exists()
    assert (output_dir / "alignment" / "registration.json").exists()
    assert (output_dir / "quality" / "cloud_after.tif").exists()
    assert (output_dir / "segmentation" / "before_mask.tif").exists()
    assert (output_dir / "segmentation" / "after_mask.tif").exists()
    assert (output_dir / "roads" / "before_roads.gpkg").exists()
    assert (output_dir / "roads" / "after_roads.gpkg").exists()
    assert (output_dir / "change" / "change_mask.tif").exists()
    assert (output_dir / "change" / "road_changes.gpkg").exists()
    assert (output_dir / "statistics" / "summary.json").exists()
    assert (output_dir / "report" / "report.html").exists()

    # Verify road change metrics
    assert summary_dict["total_roads_after_km"] > 0.0
    assert (summary_dict["new_roads_length_km"] + summary_dict["widened_roads_length_km"] + summary_dict["unchanged_roads_length_km"]) > 0.0
