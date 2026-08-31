"""
End-to-End GeoRoadAI Pipeline Orchestrator.
Executes the full photogrammetric, radiometric, neural, and topological
road change detection workflow from raw GeoTIFF inputs to GIS layers and HTML report.
"""

from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import logging
from rich.console import Console
from rich.table import Table

from georoadai.core.metadata import extract_raster_metadata, save_metadata_json
from georoadai.core.compatibility import evaluate_temporal_compatibility, save_compatibility_report
from georoadai.harmonization.footprint import compute_footprint_intersection
from georoadai.harmonization.grid import create_common_analysis_grid, reproject_raster_to_grid
from georoadai.registration.engine import register_images, save_registration_report
from georoadai.quality.detector import assess_image_quality
from georoadai.segmentation.model_adapter import get_segmenter
from georoadai.segmentation.tiling import segment_large_raster
from georoadai.network.vectorizer import vectorize_road_mask
from georoadai.change.detector import detect_road_changes, generate_change_mask_raster
from georoadai.export.report_generator import generate_html_report
from georoadai.export.raster_converter import (
    convert_geotiff_to_jpg,
    convert_directory_tifs_to_jpg,
    convert_jpg_png_to_geotiff,
    GEOTIFF_EXTENSIONS,
    PILLOW_EXTENSIONS,
)

logger = logging.getLogger("georoadai.pipeline")
console = Console()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_geotiff(path: Union[str, Path], work_dir: Path) -> Path:
    """
    Return a rasterio-compatible GeoTIFF path for the given input.

    - If ``path`` already has a GeoTIFF extension (``.tif`` / ``.tiff``) it is
      returned unchanged.
    - If ``path`` is a JPG or PNG, it is converted to a minimal GeoTIFF inside
      ``work_dir`` and that new path is returned.

    Args:
        path:     Input image path (GeoTIFF, JPG, or PNG).
        work_dir: Directory where the converted GeoTIFF will be written.

    Returns:
        Path object pointing to a valid GeoTIFF.

    Raises:
        ValueError: If the file extension is not recognised.
    """
    p = Path(path)
    suffix = p.suffix.lower()

    if suffix in GEOTIFF_EXTENSIONS:
        return p

    if suffix in PILLOW_EXTENSIONS:
        tif_out = work_dir / (p.stem + "_converted.tif")
        logger.info(f"[pipeline] Converting {p.name} ({suffix}) -> GeoTIFF for pipeline ingestion.")
        console.print(
            f"  [yellow]~[/yellow] Input [bold]{p.name}[/bold] is not a GeoTIFF — "
            f"converting to temporary GeoTIFF automatically."
        )
        return convert_jpg_png_to_geotiff(p, tif_out)

    raise ValueError(
        f"Unsupported input format '{suffix}' for '{p.name}'. "
        f"Expected one of {GEOTIFF_EXTENSIONS + PILLOW_EXTENSIONS}."
    )


def run_georoad_analysis(
    before_path: Union[str, Path],
    after_path: Union[str, Path],
    output_dir: Union[str, Path],
    threshold_width_m: float = 6.096,
    tile_size: int = 512,
    overlap: int = 128,
    model_name: str = "segformer",
    checkpoint_path: Optional[Union[str, Path]] = None,
    dem_path: Optional[Union[str, Path]] = None,
    enhancement: str = "none",
) -> Dict[str, Any]:
    """
    Run the complete GeoRoadAI pipeline on a pair of before/after satellite GeoTIFFs.
    """
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)

    # Create standard output subdirectories
    meta_dir = out_d / "metadata"
    qual_dir = out_d / "quality"
    align_dir = out_d / "alignment"
    seg_dir = out_d / "segmentation"
    roads_dir = out_d / "roads"
    chg_dir = out_d / "change"
    stats_dir = out_d / "statistics"
    rep_dir = out_d / "report"

    for d in (meta_dir, qual_dir, align_dir, seg_dir, roads_dir, chg_dir, stats_dir, rep_dir):
        d.mkdir(parents=True, exist_ok=True)

    # -----------------------------------------------------------------------
    # Input format normalisation: accept JPG / PNG alongside GeoTIFF
    # -----------------------------------------------------------------------
    before_path = _ensure_geotiff(before_path, align_dir)
    after_path = _ensure_geotiff(after_path, align_dir)

    console.print("\n[bold cyan]=== GeoRoadAI Temporal Road Change Detection Pipeline ===[/bold cyan]\n")

    # 1. Metadata Intelligence & Exact GSD Engine
    console.print("[bold blue][1/8] Inspecting Metadata & Calculating Metric GSD...[/bold blue]")
    meta_b = extract_raster_metadata(before_path)
    meta_a = extract_raster_metadata(after_path)

    save_metadata_json(meta_b, meta_dir / "before.json")
    save_metadata_json(meta_a, meta_dir / "after.json")

    console.print(f"  * BEFORE: {meta_b.filename} | GSD = {meta_b.gsd.average_gsd_m:.3f} m/px | 20-ft road = [bold]{meta_b.gsd.road_pixels_average:.1f} px[/bold] ({meta_b.gsd.feasibility.value})")
    console.print(f"  * AFTER:  {meta_a.filename} | GSD = {meta_a.gsd.average_gsd_m:.3f} m/px | 20-ft road = [bold]{meta_a.gsd.road_pixels_average:.1f} px[/bold] ({meta_a.gsd.feasibility.value})")

    # 2. Bitemporal Compatibility Check
    console.print("\n[bold blue][2/8] Evaluating Bitemporal Compatibility...[/bold blue]")
    compat = evaluate_temporal_compatibility(meta_b, meta_a)
    save_compatibility_report(compat, meta_dir / "compatibility.json")
    console.print(f"  * Compatibility Score: [bold]{compat.compatibility_score:.1f}/100[/bold] ({compat.risk_level.value})")
    if compat.warnings:
        for w in compat.warnings:
            console.print(f"    [yellow]![/yellow] {w}")

    # 3. Footprint Intersection & Common Analysis Grid (CAG)
    console.print("\n[bold blue][3/8] Geospatial Harmonization (Intersection & Reprojection)...[/bold blue]")
    intersection = compute_footprint_intersection(meta_b, meta_a)
    console.print(f"  * Overlap Area: [bold]{intersection.intersection_area_km2:.2f} km^2[/bold] in EPSG:{intersection.target_epsg}")

    grid = create_common_analysis_grid(intersection, meta_b, meta_a)
    aligned_b_path = align_dir / "aligned_before.tif"
    aligned_a_path = align_dir / "aligned_after.tif"

    reproject_raster_to_grid(before_path, aligned_b_path, grid, resampling_method="average")
    reproject_raster_to_grid(after_path, aligned_a_path, grid, resampling_method="average")
    console.print(f"  * Resampled to Common Analysis Grid ({grid.width}x{grid.height} px, GSD={grid.target_gsd_m:.2f}m)")

    # 4. Photogrammetric Co-Registration
    console.print("\n[bold blue][4/8] Co-Registration & Tie-Point Verification...[/bold blue]")
    reg_report = register_images(aligned_b_path, aligned_a_path, output_after_path=aligned_a_path)
    save_registration_report(reg_report, align_dir / "registration.json")
    console.print(f"  * Status: [bold]{reg_report.status.value}[/bold] | RMSE: {reg_report.rmse_pixels:.2f} px ({reg_report.rmse_meters:.2f}m) | NCC: {reg_report.mean_ncc_score:.2f}")

    # 5. Image Quality & Occlusion Masking
    console.print("\n[bold blue][5/8] Quality Assessment & Multi-Layer Occlusion Masking...[/bold blue]")
    q_b, cloud_b, shadow_b, canopy_b = assess_image_quality(aligned_b_path, output_dir=qual_dir, tag="before")
    q_a, cloud_a, shadow_a, canopy_a = assess_image_quality(aligned_a_path, output_dir=qual_dir, tag="after")
    console.print(f"  * T1 Quality: [bold]{q_b.overall_quality}[/bold] (Cloud: {q_b.cloud_percentage:.1f}%, Shadow: {q_b.shadow_percentage:.1f}%)")
    console.print(f"  * T2 Quality: [bold]{q_a.overall_quality}[/bold] (Cloud: {q_a.cloud_percentage:.1f}%, Shadow: {q_a.shadow_percentage:.1f}%)")

    # 6. Road Segmentation (Tiled Windowing + Gaussian Spline Blending)
    console.print("\n[bold blue][6/8] Semantic Road Segmentation & Probability Extraction...[/bold blue]")
    segmenter = get_segmenter(
        model_name=model_name,
        checkpoint_path=checkpoint_path,
        target_road_pixels=meta_b.gsd.road_pixels_average
    )

    _, _, mask_b_path = segment_large_raster(aligned_b_path, seg_dir, segmenter, tile_size=tile_size, overlap=overlap, tag="before")
    _, _, mask_a_path = segment_large_raster(aligned_a_path, seg_dir, segmenter, tile_size=tile_size, overlap=overlap, tag="after")
    console.print(f"  * Generated probability and clean binary road masks in {seg_dir.name}/")

    # 7. Road Width Estimation & Vectorization
    console.print("\n[bold blue][7/8] Distance Transform, Skeletonization & GIS Vectorization...[/bold blue]")
    roads_b_gdf = vectorize_road_mask(
        mask_b_path,
        output_gpkg_path=roads_dir / "before_roads.gpkg",
        output_geojson_path=roads_dir / "before_centerlines.geojson",
        target_min_width_m=threshold_width_m,
        tag="before"
    )

    roads_a_gdf = vectorize_road_mask(
        mask_a_path,
        output_gpkg_path=roads_dir / "after_roads.gpkg",
        output_geojson_path=roads_dir / "after_centerlines.geojson",
        target_min_width_m=threshold_width_m,
        tag="after"
    )
    console.print(f"  * T1 Vector Roads: [bold]{len(roads_b_gdf)}[/bold] features | T2 Vector Roads: [bold]{len(roads_a_gdf)}[/bold] features")

    # 8. Road-Aware Temporal Change Detection & HTML Report
    console.print("\n[bold blue][8/8] Road Network Comparison & Report Generation...[/bold blue]")
    chg_gdf, summary = detect_road_changes(
        roads_b_gdf,
        roads_a_gdf,
        cloud_mask_after_path=qual_dir / "cloud_after.tif",
        shadow_mask_after_path=qual_dir / "shadow_after.tif",
        registration_status=reg_report.status,
        registration_rmse_px=reg_report.rmse_pixels,
        target_min_width_m=threshold_width_m,
        output_gpkg_path=chg_dir / "road_changes.gpkg",
        output_summary_json=stats_dir / "summary.json",
    )

    change_mask_path = generate_change_mask_raster(
        mask_b_path,
        mask_a_path,
        chg_dir / "change_mask.tif",
        cloud_mask_path=qual_dir / "cloud_after.tif",
    )

    # 9. Convert Result GeoTIFF Rasters to High-Quality JPEG Images
    console.print("\n[bold blue]Converting Result GeoTIFF rasters into JPEG images...[/bold blue]")
    converted_jpgs = convert_directory_tifs_to_jpg(out_d, recursive=True, quality=95)
    change_jpg = chg_dir / "change_mask.jpg"

    html_path = generate_html_report(
        meta_b,
        meta_a,
        compat,
        reg_report,
        q_b,
        q_a,
        summary,
        rep_dir / "report.html",
        target_width_m=threshold_width_m
    )

    # Print Summary Table in Terminal
    table = Table(title="GeoRoadAI Road Change Summary")
    table.add_column("Change Category", justify="left", style="cyan", no_wrap=True)
    table.add_column("Length (km)", justify="right", style="green")
    table.add_column("Count", justify="right", style="magenta")
    table.add_column("Acceptance Status", justify="center", style="bold")

    table.add_row("NEW_ROAD", f"{summary.new_roads_length_km:.2f} km", str(summary.new_road_count), "CONFIRMED")
    table.add_row("ROAD_WIDENING", f"{summary.widened_roads_length_km:.2f} km", str(summary.widened_road_count), "CONFIRMED")
    table.add_row("REMOVED_ROAD", f"{summary.removed_roads_length_km:.2f} km", str(summary.removed_road_count), "CONFIRMED")
    table.add_row("UNCHANGED", f"{summary.unchanged_roads_length_km:.2f} km", str(summary.unchanged_road_count), "CONFIRMED")
    table.add_row("OCCLUDED / UNCERTAIN", f"{summary.occluded_length_km + summary.uncertain_length_km:.2f} km", "-", "UNCERTAIN")

    console.print(table)
    console.print(f"\n[bold green][SUCCESS] Analysis Complete![/bold green] Results exported to [underline]{out_d}[/underline]")
    console.print(f"  * Result Change Mask (GeoTIFF): [bold cyan]{change_mask_path}[/bold cyan]")
    console.print(f"  * Result Change Mask (JPEG):    [bold green]{change_jpg}[/bold green]")
    console.print(f"  * Converted Rasters (JPEG):    [bold cyan]{len(converted_jpgs)} images generated[/bold cyan]")
    console.print(f"  * Standalone HTML Report:      [bold cyan]{html_path}[/bold cyan]")
    console.print("  * QGIS Vector Layers:          [bold cyan]results/change/road_changes.gpkg[/bold cyan], [bold cyan]results/roads/before_roads.gpkg[/bold cyan]")

    return summary.to_dict()
