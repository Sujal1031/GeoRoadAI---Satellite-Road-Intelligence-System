"""
OSCD100 Quick-Start Script
===========================
Downloads the hkristen/oscd100 dataset from Hugging Face Hub (ZIP-based dataset).

The OSCD100 dataset uses a custom loading script and ZIP files -- it cannot be
streamed row-by-row. This script downloads only the ZIPs you need:
  - Images ZIP (~900 MB, required for before/after imagery)
  - Train Labels ZIP (~small, optional, for change masks)

Already-downloaded ZIPs are SKIPPED automatically (resumable).

Usage:
    python scripts/oscd100_quickstart.py [--skip-images] [--labels] [--run-pipeline]

Requirements:
    pip install huggingface_hub rasterio pillow numpy
"""

import os
import sys
import argparse
import zipfile
import numpy as np
from pathlib import Path

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

parser = argparse.ArgumentParser()
parser.add_argument("--skip-images",  action="store_true", help="Skip downloading the images ZIP")
parser.add_argument("--labels",       action="store_true", help="Also download train labels ZIP")
parser.add_argument("--run-pipeline", action="store_true", help="Run GeoRoadAI on sample 0 after extraction")
args = parser.parse_args()

try:
    from huggingface_hub import hf_hub_download
except ImportError:
    sys.exit("ERROR: Run: pip install huggingface_hub")

try:
    import rasterio
    from rasterio.transform import Affine
except ImportError:
    sys.exit("ERROR: Run: pip install rasterio")

REPO_ID    = "hkristen/oscd100"
EXTRACT_DIR = Path("data/oscd100")
EXTRACT_DIR.mkdir(parents=True, exist_ok=True)

FILES = {
    "images": "Onera Satellite Change Detection dataset - Images.zip",
    "labels": "Onera Satellite Change Detection dataset - Train Labels.zip",
}

print("=== OSCD100 Quick-Start ===\n")

# ── Download ─────────────────────────────────────────────────────────────────
def download_and_extract(key: str):
    filename = FILES[key]
    dest = EXTRACT_DIR / key
    if dest.exists() and any(dest.iterdir()):
        print(f"  [SKIP] {key} already extracted at {dest}/")
        return dest
    print(f"  Downloading: {filename}")
    print(f"  (Images ZIP ~900 MB -- this will take a few minutes)")
    zip_path = hf_hub_download(repo_id=REPO_ID, filename=filename, repo_type="dataset")
    print(f"  Extracting to {dest}/ ...")
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(dest)
    print(f"  Done.")
    return dest

if not args.skip_images:
    images_dir = download_and_extract("images")
else:
    images_dir = EXTRACT_DIR / "images"
    print(f"  [SKIP] Images download skipped (--skip-images)")

if args.labels:
    labels_dir = download_and_extract("labels")

# ── Load RGB pair ─────────────────────────────────────────────────────────────
def load_rgb_stack(city_dir: Path, folder: str) -> np.ndarray:
    """Stack B04/B03/B02 -> (3, H, W) uint16."""
    bands = []
    for b in ["B04", "B03", "B02"]:
        f = city_dir / folder / f"{b}.tif"
        if not f.exists():
            raise FileNotFoundError(f"Missing: {f}")
        with rasterio.open(f) as src:
            bands.append(src.read(1))
    return np.stack(bands, axis=0)

def save_geotiff(array: np.ndarray, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    b, h, w = array.shape
    with rasterio.open(path, "w", driver="GTiff", height=h, width=w,
                       count=b, dtype=str(array.dtype),
                       crs=None, transform=Affine.identity()) as dst:
        dst.write(array)
    return path

if not args.skip_images and images_dir.exists():
    # Find first city with imgs_1 + imgs_2
    city_dir = next(
        (p for p in sorted(images_dir.rglob("imgs_1")) if (p.parent / "imgs_2").exists()),
        None
    )
    if city_dir:
        city_dir = city_dir.parent
        print(f"\n[OK] Loading city: {city_dir.name}")
        before = load_rgb_stack(city_dir, "imgs_1")
        after  = load_rgb_stack(city_dir, "imgs_2")
        print(f"     before_rgb : {before.shape}  dtype={before.dtype}")
        print(f"     after_rgb  : {after.shape}   dtype={after.dtype}")

        before_tif = save_geotiff(before, EXTRACT_DIR / f"{city_dir.name}_before.tif")
        after_tif  = save_geotiff(after,  EXTRACT_DIR / f"{city_dir.name}_after.tif")
        print(f"     Saved: {before_tif.name}, {after_tif.name}")

        if args.run_pipeline:
            sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
            from georoadai.pipeline import run_georoad_analysis
            run_georoad_analysis(
                before_path=before_tif,
                after_path=after_tif,
                output_dir=EXTRACT_DIR / "pipeline" / city_dir.name,
            )
    else:
        print("\n[WARN] No city with imgs_1/imgs_2 found. Check extraction.")

print("\nDone.\n")
print("To use with the pipeline after download:")
print("  python scripts/oscd100_quickstart.py --run-pipeline")
