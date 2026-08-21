"""
Raster Converter Engine.
Converts multi-spectral satellite rasters, binary road masks, continuous probability maps,
and classified change rasters into high-quality JPEG images for preview and web reporting.

Also provides adapters to ingest JPG and PNG files as if they were GeoTIFF rasters,
enabling the full pipeline to accept .jpg, .jpeg, and .png inputs alongside .tif/.tiff.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import logging
import numpy as np
from PIL import Image
import rasterio

logger = logging.getLogger("georoadai.export.raster_converter")

# Color palette for 8-bit classified change masks
CHANGE_COLOR_MAP = {
    0: (24, 30, 42),      # 0 = Background / Off-road (Dark slate)
    1: (148, 163, 184),   # 1 = Unchanged Road (Silver/Light Slate)
    2: (34, 197, 94),     # 2 = New Road (Vibrant Green)
    3: (239, 68, 68),     # 3 = Removed Road (Bright Red)
    6: (245, 158, 11),    # 6 = Occluded / Uncertain (Amber / Orange)
}


def convert_geotiff_to_jpg(
    tif_path: Union[str, Path],
    jpg_path: Optional[Union[str, Path]] = None,
    quality: int = 95,
    stretch_percentiles: tuple = (2.0, 98.0),
) -> Path:
    """
    Convert any GeoTIFF raster to an optimized, high-fidelity JPEG image.

    Handles:
        - 3+ band RGB/multispectral satellite rasters (with percentile contrast stretching)
        - 1-band classified change rasters (with semantic category color mapping)
        - 1-band continuous probability rasters (scaled to [0, 255])
        - 1-band binary road / quality masks (scaled to [0, 255])

    Args:
        tif_path: Path to the input .tif / .tiff file.
        jpg_path: Optional path for the output .jpg file. Defaults to same name with .jpg extension.
        quality: JPEG compression quality (1-100, default 95).
        stretch_percentiles: Lower and upper percentiles for satellite image contrast stretch.

    Returns:
        Path to the saved JPEG image.
    """
    p_in = Path(tif_path)
    if not p_in.exists():
        raise FileNotFoundError(f"Source raster not found: {p_in}")

    if jpg_path is None:
        p_out = p_in.with_suffix(".jpg")
    else:
        p_out = Path(jpg_path)

    p_out.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(p_in) as src:
        count = src.count
        data = src.read()  # (bands, H, W)
        fname_lower = p_in.name.lower()

        # CASE 1: Classified Change Mask (e.g. change_mask.tif)
        if "change" in fname_lower and count == 1:
            band = data[0]
            h, w = band.shape
            rgb_arr = np.zeros((h, w, 3), dtype=np.uint8)
            # Default background color
            rgb_arr[:, :] = CHANGE_COLOR_MAP[0]

            for class_val, rgb in CHANGE_COLOR_MAP.items():
                mask = band == class_val
                if np.any(mask):
                    rgb_arr[mask] = rgb

            # For any unrecognized positive class, use cyan
            unknown_mask = (band > 0) & (~np.isin(band, list(CHANGE_COLOR_MAP.keys())))
            if np.any(unknown_mask):
                rgb_arr[unknown_mask] = (56, 189, 248)

            img = Image.fromarray(rgb_arr, mode="RGB")

        # CASE 2: Multi-band satellite imagery (3+ bands)
        elif count >= 3:
            # Take first 3 channels (RGB)
            rgb_data = data[:3].astype(np.float32)  # (3, H, W)
            rgb_arr = np.transpose(rgb_data, (1, 2, 0))  # (H, W, 3)

            # Robust contrast stretch per band
            stretched = np.zeros_like(rgb_arr, dtype=np.uint8)
            for c in range(3):
                channel = rgb_arr[:, :, c]
                valid = channel[channel > 0] if np.any(channel > 0) else channel
                if valid.size > 0:
                    p_low, p_high = np.percentile(valid, stretch_percentiles)
                    if p_high > p_low:
                        clipped = np.clip((channel - p_low) / (p_high - p_low) * 255.0, 0, 255)
                        stretched[:, :, c] = clipped.astype(np.uint8)
                    else:
                        stretched[:, :, c] = np.clip(channel, 0, 255).astype(np.uint8)
                else:
                    stretched[:, :, c] = 0

            img = Image.fromarray(stretched, mode="RGB")

        # CASE 3: Single-band Binary Mask (0/1 or uint8)
        elif "mask" in fname_lower or "shadow" in fname_lower:
            band = data[0]
            # If 0/1 binary values, scale to 0/255
            if np.max(band) <= 1:
                gray_arr = (band * 255).astype(np.uint8)
            else:
                gray_arr = np.clip(band, 0, 255).astype(np.uint8)
            img = Image.fromarray(gray_arr, mode="L")

        # CASE 4: Single-band Continuous Probability or Generic Grayscale
        else:
            band = data[0].astype(np.float32)
            max_v = float(np.max(band)) if band.size > 0 else 0.0
            min_v = float(np.min(band)) if band.size > 0 else 0.0

            if max_v <= 1.0 and min_v >= 0.0:
                gray_arr = np.clip(band * 255.0, 0, 255).astype(np.uint8)
            elif max_v > min_v:
                gray_arr = np.clip((band - min_v) / (max_v - min_v) * 255.0, 0, 255).astype(np.uint8)
            else:
                gray_arr = np.zeros_like(band, dtype=np.uint8)

            img = Image.fromarray(gray_arr, mode="L")

        img.save(p_out, "JPEG", quality=quality)

    logger.info(f"Converted {p_in} -> {p_out}")
    return p_out


# ---------------------------------------------------------------------------
# JPG / PNG Input Adapters
# ---------------------------------------------------------------------------

#: All raster-like extensions natively handled by rasterio
GEOTIFF_EXTENSIONS: Tuple[str, ...] = (".tif", ".tiff")

#: Extensions handled by the Pillow-based adapters below
PILLOW_EXTENSIONS: Tuple[str, ...] = (".jpg", ".jpeg", ".png")


def normalize_image_to_array(image_path: Union[str, Path]) -> np.ndarray:
    """
    Read a JPG or PNG image file and return a numpy array shaped ``(bands, H, W)``
    — the same layout produced by ``rasterio.DatasetReader.read()``.

    Conversion rules:
        - RGB image   → ``(3, H, W)``  dtype uint8
        - RGBA image  → ``(3, H, W)``  dtype uint8  (alpha channel is discarded)
        - Grayscale   → ``(1, H, W)``  dtype uint8

    Args:
        image_path: Absolute or relative path to a ``.jpg``, ``.jpeg``, or ``.png`` file.

    Returns:
        Numpy array of shape ``(bands, H, W)`` with dtype ``uint8``.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file extension is not a supported Pillow format.
    """
    p = Path(image_path)
    if not p.exists():
        raise FileNotFoundError(f"Image file not found: {p}")

    suffix = p.suffix.lower()
    if suffix not in PILLOW_EXTENSIONS:
        raise ValueError(
            f"normalize_image_to_array expects one of {PILLOW_EXTENSIONS}, got '{suffix}'. "
            f"Use rasterio directly for GeoTIFF files."
        )

    with Image.open(p) as img:
        # Ensure we always work in 8-bit space
        if img.mode == "RGBA":
            img = img.convert("RGB")  # drop alpha
            logger.debug(f"Dropped alpha channel from RGBA image: {p.name}")
        elif img.mode not in ("RGB", "L"):
            img = img.convert("RGB")  # e.g. palette mode P, CMYK, etc.

        arr = np.array(img, dtype=np.uint8)  # (H, W) or (H, W, 3)

    if arr.ndim == 2:
        # Grayscale: (H, W) → (1, H, W)
        return arr[np.newaxis, :, :]
    else:
        # RGB: (H, W, 3) → (3, H, W)
        return np.transpose(arr, (2, 0, 1))


def convert_jpg_png_to_geotiff(
    src_path: Union[str, Path],
    tif_path: Optional[Union[str, Path]] = None,
) -> Path:
    """
    Convert a JPG or PNG image into a minimal GeoTIFF so it can be consumed
    by downstream pipeline stages that require rasterio-compatible inputs.

    The output GeoTIFF has:
        - The same pixel dimensions and band count as the source image.
        - dtype ``uint8``.
        - A placeholder identity ``Affine`` transform (pixel coordinates only).
        - No CRS (``None``) — geospatial metadata is not available in flat images.

    Args:
        src_path: Path to the source ``.jpg``, ``.jpeg``, or ``.png`` file.
        tif_path: Destination ``.tif`` path.  Defaults to same location with ``.tif`` suffix.

    Returns:
        ``Path`` to the newly written GeoTIFF.

    Raises:
        FileNotFoundError: If ``src_path`` does not exist.
        ValueError: If the source extension is not a supported Pillow format.
    """
    import rasterio
    from rasterio.transform import Affine

    p_in = Path(src_path)
    p_out = Path(tif_path) if tif_path is not None else p_in.with_suffix(".tif")
    p_out.parent.mkdir(parents=True, exist_ok=True)

    # Read source pixels
    data = normalize_image_to_array(p_in)  # (bands, H, W), uint8
    bands, h, w = data.shape

    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": bands,
        "dtype": "uint8",
        "crs": None,                        # no geospatial reference
        "transform": Affine.identity(),    # pixel-coordinate identity
    }

    with rasterio.open(p_out, "w", **profile) as dst:
        dst.write(data)

    logger.info(f"Converted {p_in} -> {p_out} ({bands} band(s), {w}x{h} px)")
    return p_out


def convert_directory_tifs_to_jpg(
    directory: Union[str, Path],
    recursive: bool = True,
    quality: int = 95
) -> Dict[str, Path]:
    """
    Scan a directory for all .tif / .tiff files and convert each into a corresponding .jpg.

    Args:
        directory: Root directory to search for TIFF images.
        recursive: Whether to search subdirectories recursively.
        quality: JPEG compression quality (default 95).

    Returns:
        Dictionary mapping original TIFF path string to generated JPEG Path object.
    """
    root = Path(directory)
    if not root.exists():
        return {}

    pattern = "**/*.tif" if recursive else "*.tif"
    tif_files = list(root.glob(pattern)) + list(root.glob("**/*.tiff" if recursive else "*.tiff"))
    
    conversions: Dict[str, Path] = {}
    for tif_path in tif_files:
        try:
            jpg_path = convert_geotiff_to_jpg(tif_path, quality=quality)
            conversions[str(tif_path)] = jpg_path
        except Exception as e:
            logger.warning(f"Could not convert {tif_path} to JPEG: {e}")

    return conversions
