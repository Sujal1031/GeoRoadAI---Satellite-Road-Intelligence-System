"""
Automated Metadata Intelligence Engine for GeoRoadAI.
Inspects geospatial rasters, extracts photogrammetric attributes,
classifies provenance, and writes standard audit JSON metadata.
"""

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np

import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine

from georoadai.core.types import (
    BoundingBox,
    GSDResult,
    GSDSource,
    MetadataStatus,
)
from georoadai.core.crs import parse_crs_to_pyproj
from georoadai.core.gsd import calculate_gsd


@dataclass
class RasterMetadata:
    filepath: str
    filename: str
    width: int
    height: int
    bands: int
    dtype: str
    bit_depth: int
    crs_epsg: Optional[int]
    crs_wkt: Optional[str]
    is_geographic: bool
    affine_transform: Tuple[float, float, float, float, float, float]
    bounds: BoundingBox
    center_coords: Tuple[float, float]
    nodata: Optional[float]
    pixel_size_x: float
    pixel_size_y: float
    image_area_km2: float
    gsd: GSDResult
    acquisition_date: Optional[str]
    satellite: Optional[str]
    sensor: Optional[str]
    sun_elevation_deg: Optional[float]
    sun_azimuth_deg: Optional[float]
    off_nadir_angle_deg: Optional[float]
    cloud_coverage_percent: Optional[float]
    processing_level: Optional[str]
    provenance_tags: Dict[str, MetadataStatus]

    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to a serializable dictionary."""
        d = asdict(self)
        # Ensure enums are converted to strings
        d["gsd"] = {
            "gsd_x_m": self.gsd.gsd_x_m,
            "gsd_y_m": self.gsd.gsd_y_m,
            "average_gsd_m": self.gsd.average_gsd_m,
            "pixel_ground_area_m2": self.gsd.pixel_ground_area_m2,
            "source": self.gsd.source.value,
            "road_pixels_x": self.gsd.road_pixels_x,
            "road_pixels_y": self.gsd.road_pixels_y,
            "road_pixels_average": self.gsd.road_pixels_average,
            "feasibility": self.gsd.feasibility.value,
        }
        d["bounds"] = {
            "min_x": self.bounds.min_x,
            "min_y": self.bounds.min_y,
            "max_x": self.bounds.max_x,
            "max_y": self.bounds.max_y,
        }
        d["provenance_tags"] = {k: v.value if hasattr(v, "value") else str(v) for k, v in self.provenance_tags.items()}
        return d


def extract_raster_metadata(raster_path: Union[str, Path]) -> RasterMetadata:
    """
    Automatically inspect and extract all geospatial and radiometric metadata from a GeoTIFF.
    Classifies every attribute into AVAILABLE, DERIVED, ESTIMATED, or NOT_AVAILABLE.
    """
    path = Path(raster_path)
    if not path.exists():
        raise FileNotFoundError(f"Raster file does not exist: {path}")

    provenance: Dict[str, MetadataStatus] = {}

    with rasterio.open(path) as src:
        width = src.width
        height = src.height
        bands = src.count
        dtype = src.dtypes[0]
        nodata = src.nodata
        
        # Calculate bit depth
        dtype_str = str(dtype).lower()
        if "uint8" in dtype_str or "int8" in dtype_str:
            bit_depth = 8
        elif "uint16" in dtype_str or "int16" in dtype_str:
            bit_depth = 16
        elif "float32" in dtype_str or "int32" in dtype_str:
            bit_depth = 32
        elif "float64" in dtype_str:
            bit_depth = 64
        else:
            bit_depth = 8

        # CRS Parsing
        crs_raw = src.crs
        crs_pyproj = parse_crs_to_pyproj(crs_raw)
        
        if crs_pyproj is not None:
            crs_epsg = crs_pyproj.to_epsg()
            crs_wkt = crs_pyproj.to_wkt()
            is_geographic = crs_pyproj.is_geographic
            provenance["crs"] = MetadataStatus.AVAILABLE
            provenance["epsg"] = MetadataStatus.AVAILABLE if crs_epsg is not None else MetadataStatus.DERIVED
        else:
            crs_epsg = None
            crs_wkt = None
            is_geographic = False
            provenance["crs"] = MetadataStatus.NOT_AVAILABLE
            provenance["epsg"] = MetadataStatus.NOT_AVAILABLE

        # Transform and Bounds
        transform = src.transform
        affine_tuple = (transform.a, transform.b, transform.c, transform.d, transform.e, transform.f)
        
        b = src.bounds
        bounds = BoundingBox(min_x=b.left, min_y=b.bottom, max_x=b.right, max_y=b.top)
        center_coords = ((b.left + b.right) / 2.0, (b.bottom + b.top) / 2.0)
        
        pixel_size_x = abs(transform.a)
        pixel_size_y = abs(transform.e)
        
        provenance["dimensions"] = MetadataStatus.AVAILABLE
        provenance["affine_transform"] = MetadataStatus.AVAILABLE
        provenance["bounds"] = MetadataStatus.AVAILABLE

        # GSD Calculation
        centroid_lat = center_coords[1] if is_geographic else None
        gsd = calculate_gsd(affine_tuple, crs_pyproj, centroid_lat=centroid_lat)
        provenance["gsd"] = MetadataStatus.DERIVED

        # Image Ground Area in km^2
        image_area_km2 = (width * height * gsd.pixel_ground_area_m2) / 1e6
        provenance["image_area"] = MetadataStatus.DERIVED

        # Tags & Auxiliary Metadata from GDAL / TIFF tags
        tags = src.tags()
        tags_ns = src.tags(ns="IMAGE_STRUCTURE")
        
        acq_date = tags.get("ACQUISITION_DATE") or tags.get("DATETIME") or tags.get("TIFFTAG_DATETIME")
        satellite = tags.get("SATELLITE") or tags.get("PLATFORM") or tags.get("MISSION")
        sensor = tags.get("SENSOR") or tags.get("INSTRUMENT")
        sun_elev = float(tags["SUN_ELEVATION"]) if "SUN_ELEVATION" in tags else None
        sun_az = float(tags["SUN_AZIMUTH"]) if "SUN_AZIMUTH" in tags else None
        off_nadir = float(tags["OFF_NADIR_ANGLE"]) if "OFF_NADIR_ANGLE" in tags else None
        cloud_cov = float(tags["CLOUD_COVERAGE"]) if "CLOUD_COVERAGE" in tags else None
        proc_level = tags.get("PROCESSING_LEVEL") or tags.get("PRODUCT_LEVEL")

        provenance["acquisition_date"] = MetadataStatus.AVAILABLE if acq_date else MetadataStatus.NOT_AVAILABLE
        provenance["satellite"] = MetadataStatus.AVAILABLE if satellite else MetadataStatus.NOT_AVAILABLE
        provenance["sensor"] = MetadataStatus.AVAILABLE if sensor else MetadataStatus.NOT_AVAILABLE
        provenance["sun_elevation"] = MetadataStatus.AVAILABLE if sun_elev is not None else MetadataStatus.NOT_AVAILABLE
        provenance["sun_azimuth"] = MetadataStatus.AVAILABLE if sun_az is not None else MetadataStatus.NOT_AVAILABLE
        provenance["off_nadir"] = MetadataStatus.AVAILABLE if off_nadir is not None else MetadataStatus.NOT_AVAILABLE
        provenance["cloud_coverage"] = MetadataStatus.AVAILABLE if cloud_cov is not None else MetadataStatus.NOT_AVAILABLE
        provenance["processing_level"] = MetadataStatus.AVAILABLE if proc_level else MetadataStatus.NOT_AVAILABLE

    return RasterMetadata(
        filepath=str(path.absolute()),
        filename=path.name,
        width=width,
        height=height,
        bands=bands,
        dtype=str(dtype),
        bit_depth=bit_depth,
        crs_epsg=crs_epsg,
        crs_wkt=crs_wkt,
        is_geographic=is_geographic,
        affine_transform=affine_tuple,
        bounds=bounds,
        center_coords=center_coords,
        nodata=nodata,
        pixel_size_x=pixel_size_x,
        pixel_size_y=pixel_size_y,
        image_area_km2=image_area_km2,
        gsd=gsd,
        acquisition_date=acq_date,
        satellite=satellite,
        sensor=sensor,
        sun_elevation_deg=sun_elev,
        sun_azimuth_deg=sun_az,
        off_nadir_angle_deg=off_nadir,
        cloud_coverage_percent=cloud_cov,
        processing_level=proc_level,
        provenance_tags=provenance,
    )


def save_metadata_json(metadata: RasterMetadata, output_path: Union[str, Path]) -> None:
    """Save metadata structure to a formatted JSON file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(metadata.to_dict(), f, indent=2)
