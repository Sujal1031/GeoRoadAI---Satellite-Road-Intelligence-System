"""
Core type definitions, enumerations, and geospatial domain constants for GeoRoadAI.
"""

from enum import Enum
from typing import NamedTuple

# Target minimum road width in meters (20 feet = 6.096 meters)
TARGET_ROAD_MIN_WIDTH_METERS: float = 6.096


class MetadataStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    DERIVED = "DERIVED"
    ESTIMATED = "ESTIMATED"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class GSDSource(str, Enum):
    DIRECT_METADATA = "DIRECT_METADATA"
    DERIVED_FROM_TRANSFORM = "DERIVED_FROM_TRANSFORM"
    DERIVED_AFTER_REPROJECTION = "DERIVED_AFTER_REPROJECTION"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


class FeasibilityCategory(str, Enum):
    VERY_POOR = "VERY_POOR"                   # < 1.0 px across road (unresolvable)
    POOR = "POOR"                             # 1.0 - 2.0 px across road (Nyquist violated)
    DIFFICULT = "DIFFICULT"                   # 2.0 - 4.0 px across road (high ambiguity)
    POTENTIALLY_DETECTABLE = "POTENTIALLY_DETECTABLE"  # 4.0 - 7.0 px across road
    GOOD = "GOOD"                             # 7.0 - 12.0 px across road
    VERY_GOOD = "VERY_GOOD"                   # 12.0 - 20.0 px across road
    EXCELLENT = "EXCELLENT"                   # >= 20.0 px across road


class CompatibilityRisk(str, Enum):
    OPTIMAL = "OPTIMAL"
    LOW_RISK = "LOW_RISK"
    MODERATE_RISK = "MODERATE_RISK"
    HIGH_RISK = "HIGH_RISK"
    CRITICAL_MISMATCH = "CRITICAL_MISMATCH"
    REJECTED = "REJECTED"


class RegistrationStatus(str, Enum):
    REGISTRATION_SUCCESS = "REGISTRATION_SUCCESS"
    REGISTRATION_LOW_CONFIDENCE = "REGISTRATION_LOW_CONFIDENCE"
    REGISTRATION_FAILED = "REGISTRATION_FAILED"
    REGISTRATION_BYPASSED = "REGISTRATION_BYPASSED"


class OcclusionClass(str, Enum):
    CLEAR = "CLEAR"
    CLOUD = "CLOUD"
    CLOUD_SHADOW = "CLOUD_SHADOW"
    TREE_CANOPY = "TREE_CANOPY"
    BUILDING_SHADOW = "BUILDING_SHADOW"
    TERRAIN_SHADOW = "TERRAIN_SHADOW"
    WATER = "WATER"
    UNCERTAIN = "UNCERTAIN"
    INVALID = "INVALID"


class RoadClass(str, Enum):
    TARGET_ROAD = "TARGET_ROAD"           # Width >= 6.096 m
    NON_TARGET_ROAD = "NON_TARGET_ROAD"   # Width < 6.096 m
    UNCERTAIN = "UNCERTAIN"


class ChangeType(str, Enum):
    NO_CHANGE = "UNCHANGED"
    NEW_ROAD = "NEW_ROAD"
    REMOVED_ROAD = "REMOVED_ROAD"
    ROAD_EXTENSION = "ROAD_EXTENSION"
    ROAD_WIDENING = "ROAD_WIDENING"
    ROAD_NARROWING = "ROAD_NARROWING"
    OCCLUDED = "OCCLUDED"
    UNCERTAIN = "UNCERTAIN"


class AcceptanceStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    PROBABLE = "PROBABLE"
    UNCERTAIN = "UNCERTAIN"
    REJECTED = "REJECTED"


class EnhancementMethod(str, Enum):
    RAW = "RAW"
    DENOISED = "DENOISED"
    DEBLURRED = "DEBLURRED"
    SUPER_RESOLVED = "SUPER_RESOLVED"
    ENHANCED_AND_DENOISED = "ENHANCED_AND_DENOISED"


class BoundingBox(NamedTuple):
    min_x: float
    min_y: float
    max_x: float
    max_y: float


class GSDResult(NamedTuple):
    gsd_x_m: float
    gsd_y_m: float
    average_gsd_m: float
    pixel_ground_area_m2: float
    source: GSDSource
    road_pixels_x: float
    road_pixels_y: float
    road_pixels_average: float
    feasibility: FeasibilityCategory
