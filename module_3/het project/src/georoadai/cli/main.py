"""
Command-Line Interface (CLI) for GeoRoadAI.
Implements terminal commands for satellite metadata inspection, image quality auditing,
road segmentation, temporal network comparison, end-to-end analysis, and demo execution.
"""

from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.table import Table
import typer

from georoadai.core.metadata import extract_raster_metadata
from georoadai.quality.detector import assess_image_quality
from georoadai.segmentation.model_adapter import get_segmenter
from georoadai.segmentation.tiling import segment_large_raster
from georoadai.pipeline import run_georoad_analysis
from georoadai.demo.synthetic import generate_synthetic_road_scene

app = typer.Typer(
    name="georoad",
    help="GeoRoadAI: Research-grade and production-oriented multi-temporal satellite road change detection."
)
console = Console()


@app.command()
def info(
    image: Path = typer.Option(..., "--image", "-i", help="Path to input GeoTIFF satellite raster.")
):
    """Inspect raster georeferencing, exact metric GSD, and 20-ft road resolvability."""
    if not image.exists():
        console.print(f"[bold red]Error: File not found: {image}[/bold red]")
        raise typer.Exit(1)

    meta = extract_raster_metadata(image)
    
    table = Table(title=f"Metadata Intelligence: {meta.filename}")
    table.add_column("Property", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")
    table.add_column("Provenance", style="magenta")

    table.add_row("Dimensions", f"{meta.width} x {meta.height} x {meta.bands} bands", meta.provenance_tags.get("dimensions", "AVAILABLE").value)
    table.add_row("Data Type", meta.dtype, "AVAILABLE")
    table.add_row("CRS / EPSG", f"EPSG:{meta.crs_epsg}" if meta.crs_epsg else meta.crs_wkt or "Unknown", meta.provenance_tags.get("crs", "AVAILABLE").value)
    table.add_row("Exact GSD (Average)", f"{meta.gsd.average_gsd_m:.3f} meters/pixel", meta.gsd.source.value)
    table.add_row("Pixels Across 20-ft Road", f"{meta.gsd.road_pixels_average:.2f} pixels", "DERIVED")
    table.add_row("Road Resolvability Feasibility", f"{meta.gsd.feasibility.value}", "DERIVED")
    table.add_row("Acquisition Date", str(meta.acquisition_date or "N/A"), meta.provenance_tags.get("acquisition_date", "NOT_AVAILABLE").value)
    table.add_row("Satellite / Sensor", f"{meta.satellite or 'N/A'} / {meta.sensor or 'N/A'}", "AVAILABLE" if meta.satellite else "NOT_AVAILABLE")
    table.add_row("Total Ground Area", f"{meta.image_area_km2:.2f} km^2", "DERIVED")

    console.print(table)


@app.command()
def quality(
    image: Path = typer.Option(..., "--image", "-i", help="Path to input GeoTIFF satellite raster."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional directory to save quality masks.")
):
    """Audit radiometric quality, blur score, cloud %, shadow %, and tree canopy occlusion."""
    if not image.exists():
        console.print(f"[bold red]Error: File not found: {image}[/bold red]")
        raise typer.Exit(1)

    rep, _, _, _ = assess_image_quality(image, output_dir=output, tag="audit")
    
    table = Table(title=f"Quality Audit: {image.name}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Overall Quality Rating", rep.overall_quality)
    table.add_row("Cloud Coverage", f"{rep.cloud_percentage:.2f} %")
    table.add_row("Shadow Coverage", f"{rep.shadow_percentage:.2f} %")
    table.add_row("Tree Canopy Occlusion", f"{rep.tree_canopy_percentage:.2f} %")
    table.add_row("NoData Percentage", f"{rep.nodata_percentage:.2f} %")
    table.add_row("Blur Score (Laplacian Variance)", f"{rep.blur_score:.2f}")
    table.add_row("Contrast", f"{rep.contrast:.2f}")
    table.add_row("Usability Status", "USABLE FOR AI INFERENCE" if rep.is_usable else "UNUSABLE")

    console.print(table)
    console.print(f"[bold]Explanation:[/bold] {rep.explanation}")


@app.command()
def segment(
    image: Path = typer.Option(..., "--image", "-i", help="Input satellite raster."),
    output: Path = typer.Option(Path("./results_segmentation"), "--output", "-o", help="Output directory."),
    model: str = typer.Option("segformer", "--model", help="Segmentation neural architecture."),
    checkpoint: Optional[Path] = typer.Option(None, "--checkpoint", help="Path to pretrained model weights."),
    tile_size: int = typer.Option(512, "--tile-size", help="Window tile dimension."),
    overlap: int = typer.Option(128, "--overlap", help="Tile overlap stride margin.")
):
    """Extract road surface probability map and clean binary mask using windowed inference."""
    output.mkdir(parents=True, exist_ok=True)
    meta = extract_raster_metadata(image)
    segmenter = get_segmenter(model_name=model, checkpoint_path=checkpoint, target_road_pixels=meta.gsd.road_pixels_average)
    
    prob_p, _, clean_p = segment_large_raster(image, output, segmenter, tile_size=tile_size, overlap=overlap, tag="segment")
    from georoadai.export.raster_converter import convert_directory_tifs_to_jpg
    conversions = convert_directory_tifs_to_jpg(output)
    console.print(f"[bold green][SUCCESS] Segmentation Complete![/bold green] Masks saved to: {output}")
    if conversions:
        console.print(f"  * Converted [bold cyan]{len(conversions)}[/bold cyan] GeoTIFF masks to preview JPEGs.")


@app.command()
def compare(
    before: Path = typer.Option(..., "--before", "-b", help="Date 1 (Before) GeoTIFF."),
    after: Path = typer.Option(..., "--after", "-a", help="Date 2 (After) GeoTIFF."),
    output: Path = typer.Option(Path("./results"), "--output", "-o", help="Results directory."),
    threshold: float = typer.Option(6.096, "--threshold", "-t", help="Target road min width in meters (default: 6.096m / 20ft).")
):
    """Compare before and after road networks and classify topological changes."""
    run_georoad_analysis(before, after, output, threshold_width_m=threshold)


@app.command()
def analyze(
    before: Path = typer.Option(..., "--before", "-b", help="Date 1 (Before) GeoTIFF."),
    after: Path = typer.Option(..., "--after", "-a", help="Date 2 (After) GeoTIFF."),
    output: Path = typer.Option(Path("./results"), "--output", "-o", help="Results directory."),
    threshold: float = typer.Option(6.096, "--threshold", "-t", help="Target road min width in meters (default: 6.096m / 20ft)."),
    tile_size: int = typer.Option(512, "--tile-size", help="Window tile size."),
    overlap: int = typer.Option(128, "--overlap", help="Tile overlap in pixels."),
    model: str = typer.Option("segformer", "--model", help="Segmentation model architecture."),
    checkpoint: Optional[Path] = typer.Option(None, "--checkpoint", help="Path to deep learning checkpoint."),
    dem: Optional[Path] = typer.Option(None, "--dem", help="Optional DEM GeoTIFF for terrain analysis."),
    enhancement: str = typer.Option("none", "--enhancement", help="Optional enhancement mode (none, denoise, superresolution).")
):
    """Run the complete end-to-end GeoRoadAI pipeline on a multi-temporal pair."""
    run_georoad_analysis(
        before_path=before,
        after_path=after,
        output_dir=output,
        threshold_width_m=threshold,
        tile_size=tile_size,
        overlap=overlap,
        model_name=model,
        checkpoint_path=checkpoint,
        dem_path=dem,
        enhancement=enhancement,
    )


@app.command()
def demo(
    output: Path = typer.Option(Path("./results_demo"), "--output", "-o", help="Output directory for demo artifacts.")
):
    """
    Run one-command automated demonstration using synthetic georeferenced satellite rasters.
    Generates synthetic before/after GeoTIFFs and executes the entire pipeline.
    """
    console.print("\n[bold yellow]============================================================[/bold yellow]")
    console.print("[bold yellow] DEMONSTRATION MODE: GENERATING SYNTHETIC GEOREFERENCED DATA [/bold yellow]")
    console.print("[bold yellow] NOTICE: DEMO DATA IS FOR SOFTWARE VALIDATION, NOT ACCURACY  [/bold yellow]")
    console.print("[bold yellow]============================================================[/bold yellow]\n")

    demo_input_dir = output / "demo_inputs"
    t1_path, t2_path = generate_synthetic_road_scene(demo_input_dir)
    console.print(f"Generated synthetic GeoTIFFs in: {demo_input_dir}")

    run_georoad_analysis(
        before_path=t1_path,
        after_path=t2_path,
        output_dir=output,
        threshold_width_m=6.096
    )


@app.command()
def qgis(
    results: Path = typer.Option(Path("./results"), "--results", "-r", help="Directory containing GeoRoadAI pipeline outputs."),
    output_qgs: Path = typer.Option(Path("./results/georoadai_project.qgs"), "--output", "-o", help="Output .qgs project path.")
):
    """Generate a pre-configured, styled QGIS project file for one-click visual inspection."""
    from georoadai.export.qgis_project import generate_qgis_project_file
    p = generate_qgis_project_file(results, output_qgs)
    console.print(f"[bold green][SUCCESS] QGIS project file created:[/bold green] {p}")


@app.command(name="stress-test")
def stress_test(
    output: Path = typer.Option(Path("./results_stress"), "--output", "-o", help="Output directory for stress test logs.")
):
    """Execute automated misregistration and resolution degradation stress testing sweeps."""
    from georoadai.demo.synthetic import generate_synthetic_road_scene
    from georoadai.research.stress_tests import run_registration_error_sweep
    from georoadai.network.vectorizer import vectorize_road_mask
    from georoadai.segmentation.model_adapter import get_segmenter
    from georoadai.segmentation.tiling import segment_large_raster

    output.mkdir(parents=True, exist_ok=True)
    demo_inputs = output / "inputs"
    t1_p, t2_p = generate_synthetic_road_scene(demo_inputs)

    segmenter = get_segmenter("segformer", target_road_pixels=12.2)
    _, _, mask_b = segment_large_raster(t1_p, output / "seg", segmenter, tag="b")
    _, _, mask_a = segment_large_raster(t2_p, output / "seg", segmenter, tag="a")

    gdf_b = vectorize_road_mask(mask_b, tag="b")
    gdf_a = vectorize_road_mask(mask_a, tag="a")

    console.print("\n[bold cyan]Running Registration Shift Stress Test (0.0 to 5.0 px)...[/bold cyan]")
    records = run_registration_error_sweep(gdf_b, gdf_a, pixel_shifts=[0.0, 0.5, 1.0, 2.0, 4.0])

    t = Table(title="Registration Shift Error Sweep")
    t.add_column("Shift (px)", justify="right")
    t.add_column("Shift (m)", justify="right")
    t.add_column("Status", justify="center")
    t.add_column("Uncertain (km)", justify="right")

    for r in records:
        t.add_row(str(r["shift_pixels"]), str(r["shift_meters"]), r["registration_status"], f"{r['uncertain_length_km']:.3f}")

    console.print(t)
    console.print(f"[bold green][SUCCESS] Stress test completed successfully![/bold green]")


@app.command(name="convert")
def convert_raster(
    image: Path = typer.Option(..., "--image", "-i", help="Input GeoTIFF raster (.tif / .tiff)."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output JPEG path (.jpg)."),
    quality: int = typer.Option(95, "--quality", "-q", help="JPEG quality (1-100).")
):
    """Convert any GeoTIFF raster into a high-quality JPEG image."""
    from georoadai.export.raster_converter import convert_geotiff_to_jpg
    if not image.exists():
        console.print(f"[bold red]Error: File not found: {image}[/bold red]")
        raise typer.Exit(1)

    jpg_p = convert_geotiff_to_jpg(image, output, quality=quality)
    console.print(f"[bold green][SUCCESS] Converted GeoTIFF to JPEG:[/bold green] {jpg_p}")


@app.command(name="convert-all")
def convert_all(
    directory: Path = typer.Option(..., "--directory", "-d", help="Directory containing .tif rasters to convert."),
    quality: int = typer.Option(95, "--quality", "-q", help="JPEG quality (1-100).")
):
    """Recursively convert all GeoTIFF (.tif) images in a directory into JPEG (.jpg) images."""
    from georoadai.export.raster_converter import convert_directory_tifs_to_jpg
    if not directory.exists():
        console.print(f"[bold red]Error: Directory not found: {directory}[/bold red]")
        raise typer.Exit(1)

    conversions = convert_directory_tifs_to_jpg(directory, recursive=True, quality=quality)
    console.print(f"[bold green][SUCCESS] Converted {len(conversions)} GeoTIFF rasters to JPEG in:[/bold green] {directory}")
    for tif_p, jpg_p in conversions.items():
        console.print(f"  * {Path(tif_p).name} -> [cyan]{jpg_p.name}[/cyan]")


def main():
    app()


if __name__ == "__main__":
    main()

