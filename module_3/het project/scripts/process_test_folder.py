"""
Process Test Folder Script
==========================
Automates running the full GeoRoadAI pipeline on Sentinel-2 / OSCD samples
located in the 'test folder/' directory.

Usage:
    py scripts/process_test_folder.py --sample test_000
    py scripts/process_test_folder.py --all
"""

import sys
import argparse
from pathlib import Path
import rasterio
from rasterio.transform import Affine
import numpy as np

# Ensure src is in Python path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from georoadai.pipeline import run_georoad_analysis
from georoadai.export.raster_converter import convert_directory_tifs_to_jpg


def stack_sentinel_rgb(band_folder: Path, out_file: Path) -> Path:
    """Stack Sentinel-2 bands B04 (Red), B03 (Green), B02 (Blue) into a single 3-band GeoTIFF."""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    bands = []
    for b in ["B04", "B03", "B02"]:
        tif_p = band_folder / f"{b}.tif"
        if not tif_p.exists():
            tif_p = band_folder / f"{b}.tiff"
        if not tif_p.exists():
            raise FileNotFoundError(f"Missing required band file: {tif_p}")
        with rasterio.open(tif_p) as src:
            bands.append(src.read(1))

    arr = np.stack(bands, axis=0)  # (3, H, W)
    b, h, w = arr.shape

    # Standard geospatial raster transform: top-left at (0, h), pixel size (1, -1)
    transform = Affine(1.0, 0.0, 0.0, 0.0, -1.0, float(h))
    with rasterio.open(
        out_file,
        "w",
        driver="GTiff",
        height=h,
        width=w,
        count=b,
        dtype=str(arr.dtype),
        crs="EPSG:3857",
        transform=transform
    ) as dst:
        dst.write(arr)

    return out_file


def process_sample(sample_dir: Path, output_root: Path):
    """Run full GeoRoadAI pipeline on a single test folder sample."""
    sample_name = sample_dir.name
    print(f"\n========================================================")
    print(f" Processing: {sample_name} from {sample_dir}")
    print(f"========================================================")

    # Check for imgs_1_rect and imgs_2_rect
    dir_1 = sample_dir / "imgs_1_rect"
    dir_2 = sample_dir / "imgs_2_rect"

    if not dir_1.exists() or not dir_2.exists():
        # Fallback to imgs_1 / imgs_2 if present
        dir_1 = sample_dir / "imgs_1"
        dir_2 = sample_dir / "imgs_2"

    if not dir_1.exists() or not dir_2.exists():
        print(f"[ERROR] Could not find before/after image directories in {sample_dir}")
        return

    work_dir = output_root / sample_name / "inputs"
    results_dir = output_root / sample_name / "results"

    print(" -> Stacking Sentinel-2 bands into RGB GeoTIFFs...")
    before_rgb = stack_sentinel_rgb(dir_1, work_dir / f"{sample_name}_before_rgb.tif")
    after_rgb = stack_sentinel_rgb(dir_2, work_dir / f"{sample_name}_after_rgb.tif")
    print(f"    Before: {before_rgb}")
    print(f"    After:  {after_rgb}")

    print(" -> Running End-to-End GeoRoadAI Analysis...")
    run_georoad_analysis(
        before_path=before_rgb,
        after_path=after_rgb,
        output_dir=results_dir,
    )

    print(" -> Converting result GeoTIFFs to JPEG for easy preview...")
    conversions = convert_directory_tifs_to_jpg(results_dir, recursive=True)
    print(f" -> Converted {len(conversions)} TIFF files to JPEG.")
    for tif_p, jpg_p in conversions.items():
        print(f"    * {Path(tif_p).name} -> {jpg_p.name}")

    html_report = results_dir / "report.html"
    if html_report.exists():
        print(f"\n [SUCCESS] HTML Report generated: {html_report.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="Run GeoRoadAI on 'test folder/' samples.")
    parser.add_argument("--sample", type=str, default="test_000", help="Subfolder name inside 'test folder' (e.g. test_000).")
    parser.add_argument("--all", action="store_true", help="Process all samples found in 'test folder/'.")
    parser.add_argument("--output", type=str, default="./results_test_folder", help="Output directory.")
    args = parser.parse_args()

    base_test_dir = ROOT_DIR / "test folder"
    if not base_test_dir.exists():
        print(f"Error: Directory '{base_test_dir}' not found.")
        sys.exit(1)

    out_root = ROOT_DIR / args.output

    if args.all:
        samples = sorted([p for p in base_test_dir.iterdir() if p.is_dir()])
        print(f"Found {len(samples)} test samples: {[s.name for s in samples]}")
        for s in samples:
            process_sample(s, out_root)
    else:
        sample_dir = base_test_dir / args.sample
        if not sample_dir.exists():
            print(f"Error: Sample '{args.sample}' not found in {base_test_dir}")
            sys.exit(1)
        process_sample(sample_dir, out_root)


if __name__ == "__main__":
    main()
