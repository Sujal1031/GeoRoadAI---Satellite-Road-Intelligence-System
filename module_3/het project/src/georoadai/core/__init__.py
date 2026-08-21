"""
Core geospatial abstractions, metadata intelligence, geodesy, and domain types.
"""

from georoadai.core.types import (
    TARGET_ROAD_MIN_WIDTH_METERS,
    AcceptanceStatus,
    BoundingBox,
    ChangeType,
    CompatibilityRisk,
    EnhancementMethod,
    FeasibilityCategory,
    GSDResult,
    GSDSource,
    MetadataStatus,
    OcclusionClass,
    RegistrationStatus,
    RoadClass,
)

__all__ = [
    "TARGET_ROAD_MIN_WIDTH_METERS",
    "MetadataStatus",
    "GSDSource",
    "FeasibilityCategory",
    "CompatibilityRisk",
    "RegistrationStatus",
    "OcclusionClass",
    "RoadClass",
    "ChangeType",
    "AcceptanceStatus",
    "EnhancementMethod",
    "BoundingBox",
    "GSDResult",
]
