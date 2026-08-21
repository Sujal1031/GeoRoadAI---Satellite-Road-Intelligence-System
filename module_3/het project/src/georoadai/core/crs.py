"""
CRS and Geodetic Projection Engine for GeoRoadAI.
Handles geographic to projected metric conversions, UTM zone auto-derivation,
and WGS84 ellipsoidal distance calculations.
"""

import math
from typing import Optional, Tuple
import pyproj


# WGS84 Reference Ellipsoid Parameters
WGS84_A: float = 6378137.0          # Semi-major axis in meters
WGS84_F: float = 1.0 / 298.257223563 # Flattening
WGS84_E2: float = 2.0 * WGS84_F - WGS84_F ** 2 # First eccentricity squared


def get_utm_epsg_from_lon_lat(lon: float, lat: float) -> int:
    """
    Calculate the optimal UTM EPSG code for a given longitude and latitude centroid.
    """
    # Constrain longitude to [-180, 180)
    lon_norm = (lon + 180.0) % 360.0 - 180.0
    zone_number = int((lon_norm + 180.0) / 6.0) + 1
    
    # Special Svalbard / Norway exceptions if necessary, standard UTM otherwise
    if lat >= 0:
        return 32600 + zone_number  # WGS84 / UTM Northern Hemisphere
    else:
        return 32700 + zone_number  # WGS84 / UTM Southern Hemisphere


def compute_wgs84_metric_radii(lat_deg: float) -> Tuple[float, float]:
    """
    Compute meridional radius of curvature M(phi) and prime vertical radius N(phi)
    at a given latitude on the WGS84 ellipsoid.
    
    Returns:
        Tuple of (M, N) in meters.
    """
    phi_rad = math.radians(lat_deg)
    sin_phi = math.sin(phi_rad)
    denom = math.sqrt(1.0 - WGS84_E2 * sin_phi ** 2)
    
    m_phi = (WGS84_A * (1.0 - WGS84_E2)) / (denom ** 3)
    n_phi = WGS84_A / denom
    return m_phi, n_phi


def degrees_to_meters_at_lat(delta_lon_deg: float, delta_lat_deg: float, lat_deg: float) -> Tuple[float, float]:
    """
    Convert angular geographic resolution (degrees) into physical ground metric distance (meters)
    at a specific latitude on the WGS84 ellipsoid.
    
    Returns:
        Tuple of (dx_meters, dy_meters)
    """
    m_phi, n_phi = compute_wgs84_metric_radii(lat_deg)
    phi_rad = math.radians(lat_deg)
    
    dy_meters = m_phi * abs(math.radians(delta_lat_deg))
    dx_meters = n_phi * math.cos(phi_rad) * abs(math.radians(delta_lon_deg))
    return dx_meters, dy_meters


def parse_crs_to_pyproj(crs_obj: Optional[any]) -> Optional[pyproj.CRS]:
    """Parse various CRS representations (EPSG, WKT, PROJ4 string, Rasterio CRS) into a PyProj CRS."""
    if crs_obj is None:
        return None
    try:
        if isinstance(crs_obj, pyproj.CRS):
            return crs_obj
        if hasattr(crs_obj, "to_wkt"):
            return pyproj.CRS.from_wkt(crs_obj.to_wkt())
        if isinstance(crs_obj, int):
            return pyproj.CRS.from_epsg(crs_obj)
        if isinstance(crs_obj, str):
            return pyproj.CRS.from_user_input(crs_obj)
        return pyproj.CRS.from_user_input(str(crs_obj))
    except Exception:
        return None
