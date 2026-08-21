"""
Unit tests for GeoTIFF to JPEG Raster Conversion engine,
and for the JPG/PNG input adapter functions.
"""

from pathlib import Path
import numpy as np
from PIL import Image
import pytest
import rasterio
from rasterio.transform import from_origin

from georoadai.export.raster_converter import (
    convert_geotiff_to_jpg,
    convert_directory_tifs_to_jpg,
    normalize_image_to_array,
    convert_jpg_png_to_geotiff,
    GEOTIFF_EXTENSIONS,
    PILLOW_EXTENSIONS,
)
from georoadai.pipeline import _ensure_geotiff


def _create_sample_geotiff(path: Path, data: np.ndarray, count: int = 1, dtype: str = "uint8") -> Path:
    """Helper to write sample numpy data to a GeoTIFF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    transform = from_origin(500000, 4200000, 0.5, 0.5)
    
    if data.ndim == 2:
        h, w = data.shape
        data_to_write = data[np.newaxis, :, :]
    else:
        count, h, w = data.shape
        data_to_write = data

    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": count,
        "dtype": dtype,
        "crs": "EPSG:32610",
        "transform": transform,
    }

    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data_to_write)

    return path


def test_convert_rgb_satellite_geotiff_to_jpg(tmp_path: Path):
    """Test converting a 3-band RGB satellite raster to JPEG."""
    rgb_arr = np.random.randint(50, 200, size=(3, 100, 100), dtype=np.uint8)
    tif_p = tmp_path / "satellite.tif"
    _create_sample_geotiff(tif_p, rgb_arr, count=3, dtype="uint8")

    jpg_p = convert_geotiff_to_jpg(tif_p)
    assert jpg_p.exists()
    assert jpg_p.suffix.lower() == ".jpg"

    # Verify output is a valid JPEG with same dimensions
    with Image.open(jpg_p) as img:
        assert img.format == "JPEG"
        assert img.size == (100, 100)
        assert img.mode == "RGB"


def test_convert_change_mask_to_colored_jpg(tmp_path: Path):
    """Test converting an 8-bit classified change mask raster to a semantic colored JPEG."""
    change_arr = np.zeros((100, 100), dtype=np.uint8)
    change_arr[20:40, 20:80] = 1  # Unchanged
    change_arr[50:70, 20:80] = 2  # New Road
    change_arr[80:90, 20:80] = 3  # Removed Road
    change_arr[10:15, 20:80] = 6  # Occluded

    tif_p = tmp_path / "change_mask.tif"
    _create_sample_geotiff(tif_p, change_arr, count=1, dtype="uint8")

    jpg_p = convert_geotiff_to_jpg(tif_p)
    assert jpg_p.exists()

    with Image.open(jpg_p) as img:
        assert img.format == "JPEG"
        assert img.size == (100, 100)
        assert img.mode == "RGB"
        # Check that green new-road pixels exist in the converted image
        img_np = np.array(img)
        # New road region should have high green channel
        green_sample = img_np[60, 50]
        assert green_sample[1] > 150  # High green value for Class 2


def test_convert_binary_mask_to_jpg(tmp_path: Path):
    """Test converting a 1-band binary mask to JPEG."""
    mask_arr = np.zeros((80, 80), dtype=np.uint8)
    mask_arr[30:50, :] = 1  # Road mask

    tif_p = tmp_path / "road_mask.tif"
    _create_sample_geotiff(tif_p, mask_arr, count=1, dtype="uint8")

    jpg_p = convert_geotiff_to_jpg(tif_p)
    assert jpg_p.exists()

    with Image.open(jpg_p) as img:
        assert img.format == "JPEG"
        assert img.size == (80, 80)


def test_convert_probability_raster_to_jpg(tmp_path: Path):
    """Test converting a continuous float probability raster to JPEG."""
    prob_arr = np.linspace(0.0, 1.0, num=50 * 50, dtype=np.float32).reshape((50, 50))
    tif_p = tmp_path / "road_probability.tif"
    _create_sample_geotiff(tif_p, prob_arr, count=1, dtype="float32")

    jpg_p = convert_geotiff_to_jpg(tif_p)
    assert jpg_p.exists()

    with Image.open(jpg_p) as img:
        assert img.format == "JPEG"
        assert img.size == (50, 50)


def test_convert_directory_tifs_to_jpg(tmp_path: Path):
    """Test batch recursive directory conversion."""
    dir_a = tmp_path / "subdir_a"
    dir_b = tmp_path / "subdir_b"
    
    _create_sample_geotiff(dir_a / "mask_a.tif", np.ones((50, 50), dtype=np.uint8))
    _create_sample_geotiff(dir_b / "mask_b.tif", np.zeros((50, 50), dtype=np.uint8))

    conversions = convert_directory_tifs_to_jpg(tmp_path, recursive=True)
    assert len(conversions) == 2
    assert (dir_a / "mask_a.jpg").exists()
    assert (dir_b / "mask_b.jpg").exists()


# ---------------------------------------------------------------------------
# JPG / PNG Adapter Tests
# ---------------------------------------------------------------------------


def _create_sample_jpg(path: Path, width: int = 64, height: int = 64) -> Path:
    """Helper: write a small RGB JPEG to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.random.randint(30, 220, (height, width, 3), dtype=np.uint8)
    Image.fromarray(arr, mode="RGB").save(path, "JPEG", quality=95)
    return path


def _create_sample_png(path: Path, mode: str = "RGB", width: int = 64, height: int = 64) -> Path:
    """Helper: write a small PNG in a given mode to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if mode == "RGBA":
        arr = np.random.randint(30, 220, (height, width, 4), dtype=np.uint8)
    elif mode == "L":
        arr = np.random.randint(30, 220, (height, width), dtype=np.uint8)
    else:  # RGB
        arr = np.random.randint(30, 220, (height, width, 3), dtype=np.uint8)
    Image.fromarray(arr, mode=mode).save(path, "PNG")
    return path


def test_normalize_rgb_jpg_to_array(tmp_path: Path):
    """normalize_image_to_array on an RGB JPEG returns (3, H, W) uint8 array."""
    jpg_p = _create_sample_jpg(tmp_path / "sample.jpg", width=80, height=60)
    arr = normalize_image_to_array(jpg_p)

    assert arr.ndim == 3
    assert arr.shape == (3, 60, 80),  f"Expected (3,60,80), got {arr.shape}"
    assert arr.dtype == np.uint8


def test_normalize_rgba_png_drops_alpha(tmp_path: Path):
    """normalize_image_to_array on an RGBA PNG returns (3, H, W) — alpha dropped."""
    png_p = _create_sample_png(tmp_path / "rgba.png", mode="RGBA", width=50, height=50)
    arr = normalize_image_to_array(png_p)

    assert arr.shape[0] == 3, "Alpha channel should be dropped — expected 3 bands"
    assert arr.shape == (3, 50, 50)
    assert arr.dtype == np.uint8


def test_normalize_grayscale_png(tmp_path: Path):
    """normalize_image_to_array on a grayscale PNG returns (1, H, W)."""
    png_p = _create_sample_png(tmp_path / "gray.png", mode="L", width=40, height=40)
    arr = normalize_image_to_array(png_p)

    assert arr.shape == (1, 40, 40), f"Expected (1,40,40), got {arr.shape}"
    assert arr.dtype == np.uint8


def test_normalize_image_raises_on_unsupported_extension(tmp_path: Path):
    """normalize_image_to_array raises ValueError for non-Pillow extensions."""
    fake_tif = tmp_path / "image.tif"
    fake_tif.write_bytes(b"")
    with pytest.raises(ValueError, match="normalize_image_to_array expects"):
        normalize_image_to_array(fake_tif)


def test_convert_jpg_png_to_geotiff_roundtrip(tmp_path: Path):
    """Round-trip: PNG -> GeoTIFF -> rasterio.read() preserves shape and dtype."""
    png_p = _create_sample_png(tmp_path / "input.png", mode="RGB", width=70, height=55)
    tif_p = tmp_path / "output.tif"

    result_path = convert_jpg_png_to_geotiff(png_p, tif_p)

    assert result_path.exists()
    assert result_path.suffix.lower() == ".tif"

    with rasterio.open(result_path) as ds:
        data = ds.read()  # (bands, H, W)
        assert data.shape == (3, 55, 70), f"Unexpected shape {data.shape}"
        assert data.dtype == np.uint8
        assert ds.count == 3


def test_ensure_geotiff_passthrough_for_tif(tmp_path: Path):
    """_ensure_geotiff returns the original path unchanged for .tif inputs."""
    tif_p = tmp_path / "existing.tif"
    # Write a minimal GeoTIFF so the path actually exists
    _create_sample_geotiff(tif_p, np.zeros((10, 10), dtype=np.uint8))

    result = _ensure_geotiff(tif_p, tmp_path)
    assert result == tif_p


def test_ensure_geotiff_converts_png(tmp_path: Path):
    """_ensure_geotiff converts a PNG and returns a valid .tif path."""
    png_p = _create_sample_png(tmp_path / "before.png", mode="RGB", width=32, height=32)
    work_dir = tmp_path / "work"
    work_dir.mkdir()

    result = _ensure_geotiff(png_p, work_dir)

    assert result.suffix.lower() == ".tif"
    assert result.exists()
    with rasterio.open(result) as ds:
        assert ds.count == 3
        assert ds.width == 32
        assert ds.height == 32
