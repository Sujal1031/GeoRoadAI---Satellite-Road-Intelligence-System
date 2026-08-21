"""
Bitemporal Metadata Compatibility Engine for GeoRoadAI.
Evaluates sensor, resolution, seasonal, and geometric compatibility between
BEFORE and AFTER acquisitions, generating risk scores and audit warnings.
"""

from dataclasses import asdict, dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from georoadai.core.types import CompatibilityRisk
from georoadai.core.metadata import RasterMetadata


@dataclass
class CompatibilityReport:
    compatibility_score: float  # 0.0 to 100.0
    risk_level: CompatibilityRisk
    gsd_ratio: float
    gsd_before_m: float
    gsd_after_m: float
    crs_match: bool
    same_sensor: bool
    temporal_delta_days: Optional[float]
    seasonal_match: Optional[bool]
    sun_elevation_delta_deg: Optional[float]
    off_nadir_delta_deg: Optional[float]
    warnings: List[str]
    is_acceptable: bool

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["risk_level"] = self.risk_level.value
        return d


def evaluate_temporal_compatibility(before_meta: RasterMetadata, after_meta: RasterMetadata) -> CompatibilityReport:
    """
    Perform a comprehensive multi-factor compatibility evaluation between BEFORE and AFTER images.
    """
    warnings: List[str] = []
    penalty: float = 0.0

    # 1. GSD Ratio Analysis
    gsd_b = before_meta.gsd.average_gsd_m
    gsd_a = after_meta.gsd.average_gsd_m
    gsd_ratio = max(gsd_b, gsd_a) / max(min(gsd_b, gsd_a), 1e-6)

    if gsd_ratio > 4.0:
        penalty += 35.0
        warnings.append(
            f"CRITICAL GSD MISMATCH: GSD ratio {gsd_ratio:.2f}x exceeds 4.0x threshold "
            f"({gsd_b:.2f}m vs {gsd_a:.2f}m). Significant resolution bias expected."
        )
    elif gsd_ratio > 2.0:
        penalty += 15.0
        warnings.append(
            f"GSD MISMATCH WARNING: GSD ratio {gsd_ratio:.2f}x ({gsd_b:.2f}m vs {gsd_a:.2f}m). "
            "Anti-aliased resampling will be applied onto common analysis grid."
        )

    # 2. CRS Compatibility
    crs_match = (
        before_meta.crs_epsg is not None
        and after_meta.crs_epsg is not None
        and before_meta.crs_epsg == after_meta.crs_epsg
    )
    if not crs_match:
        penalty += 5.0
        warnings.append(
            f"CRS DIVERGENCE: Before CRS (EPSG:{before_meta.crs_epsg}) != After CRS (EPSG:{after_meta.crs_epsg}). "
            "Automated reprojection to common metric UTM zone will be performed."
        )

    # 3. Sensor & Satellite Platform
    same_sensor = (
        before_meta.satellite is not None
        and after_meta.satellite is not None
        and before_meta.satellite.lower() == after_meta.satellite.lower()
    )
    if not same_sensor and (before_meta.satellite or after_meta.satellite):
        penalty += 10.0
        warnings.append(
            f"CROSS-SENSOR WARNING: Different satellites ({before_meta.satellite} vs {after_meta.satellite}). "
            "Spectral response curves differ; relative radiometry normalization recommended."
        )

    # 4. Temporal Dates & Phenology
    temporal_delta_days: Optional[float] = None
    seasonal_match: Optional[bool] = None

    if before_meta.acquisition_date and after_meta.acquisition_date:
        try:
            # Try ISO formats
            d1 = datetime.fromisoformat(before_meta.acquisition_date.replace("Z", "+00:00"))
            d2 = datetime.fromisoformat(after_meta.acquisition_date.replace("Z", "+00:00"))
            delta = abs((d2 - d1).total_seconds()) / 86400.0
            temporal_delta_days = delta

            # Check seasonal month difference
            month_diff = abs(d1.month - d2.month)
            if month_diff > 6:
                month_diff = 12 - month_diff
            seasonal_match = month_diff <= 2

            if not seasonal_match:
                penalty += 12.0
                warnings.append(
                    f"SEASONAL DISCORDANCE WARNING: Acquisitions are in different seasons "
                    f"(Month {d1.month} vs {d2.month}). Foliage phenology and soil moisture will differ."
                )
        except Exception:
            pass

    # 5. Sun & Off-Nadir Viewing Geometry
    sun_elev_delta: Optional[float] = None
    if before_meta.sun_elevation_deg is not None and after_meta.sun_elevation_deg is not None:
        sun_elev_delta = abs(before_meta.sun_elevation_deg - after_meta.sun_elevation_deg)
        if sun_elev_delta > 25.0:
            penalty += 10.0
            warnings.append(
                f"SUN ELEVATION DELTA WARNING: {sun_elev_delta:.1f}° difference in solar elevation. "
                "Shadow length disparity across tall structures and tree canopies."
            )

    off_nadir_delta: Optional[float] = None
    if before_meta.off_nadir_angle_deg is not None and after_meta.off_nadir_angle_deg is not None:
        off_nadir_delta = abs(before_meta.off_nadir_angle_deg - after_meta.off_nadir_angle_deg)
        if off_nadir_delta > 15.0:
            penalty += 15.0
            warnings.append(
                f"VIEWING ANGLE PARALLAX WARNING: {off_nadir_delta:.1f}° off-nadir angle divergence. "
                "Tall structure lean and terrain relief displacement may cause registration shear."
            )

    # Calculate final score
    score = max(0.0, min(100.0, 100.0 - penalty))

    if score >= 85.0:
        risk_level = CompatibilityRisk.OPTIMAL
    elif score >= 70.0:
        risk_level = CompatibilityRisk.LOW_RISK
    elif score >= 50.0:
        risk_level = CompatibilityRisk.MODERATE_RISK
    elif score >= 30.0:
        risk_level = CompatibilityRisk.HIGH_RISK
    else:
        risk_level = CompatibilityRisk.CRITICAL_MISMATCH

    is_acceptable = score >= 30.0

    return CompatibilityReport(
        compatibility_score=score,
        risk_level=risk_level,
        gsd_ratio=gsd_ratio,
        gsd_before_m=gsd_b,
        gsd_after_m=gsd_a,
        crs_match=crs_match,
        same_sensor=same_sensor,
        temporal_delta_days=temporal_delta_days,
        seasonal_match=seasonal_match,
        sun_elevation_delta_deg=sun_elev_delta,
        off_nadir_delta_deg=off_nadir_delta,
        warnings=warnings,
        is_acceptable=is_acceptable,
    )


def save_compatibility_report(report: CompatibilityReport, output_path: Union[str, Path]) -> None:
    """Save compatibility report to JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)
