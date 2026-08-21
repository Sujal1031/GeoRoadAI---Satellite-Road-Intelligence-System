"""
Pydantic v2 configuration schema for GeoRoadAI.
"""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class GeneralConfig(BaseModel):
    project_name: str = Field(default="GeoRoadAI_Analysis", description="Project run identifier")
    output_dir: str = Field(default="./outputs", description="Base output directory for artifacts")
    device: str = Field(default="cuda", description="Execution device (cuda, cpu, mps)")
    random_seed: int = Field(default=42, description="Random seed for reproducibility")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(default="INFO")
    num_workers: int = Field(default=4, description="Data loader and multiprocessing worker count")


class HarmonizationConfig(BaseModel):
    target_crs: Optional[str] = Field(
        default=None,
        description="Target CRS (e.g., 'EPSG:32610'). If None, automatically determined from scene centroid UTM zone."
    )
    resampling_method: Literal["bilinear", "cubic", "lanczos", "average", "nearest"] = Field(
        default="average",
        description="Resampling filter for spatial grid harmonization. 'average' is recommended when downsampling."
    )
    min_overlap_ratio: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Minimum intersection overlap ratio between T1 and T2 to proceed."
    )
    force_common_resolution: Optional[float] = Field(
        default=None,
        description="Explicit target GSD in meters. If None, uses coarser GSD of the two images."
    )


class RegistrationConfig(BaseModel):
    enabled: bool = Field(default=True, description="Enable photogrammetric co-registration")
    method: Literal["phase_correlation", "sift", "superpoint", "loftr", "hybrid"] = Field(
        default="loftr",
        description="Core tie-point feature extraction algorithm"
    )
    transform_type: Literal["rigid", "affine", "homography", "thin_plate_spline"] = Field(
        default="affine",
        description="Geometric transformation model"
    )
    max_rmse_pixels: float = Field(
        default=1.5,
        description="Maximum permissible tie-point RMSE before raising REGISTRATION_FAILED"
    )
    min_inlier_count: int = Field(
        default=15,
        description="Minimum number of verified RANSAC inliers required for valid registration"
    )
    min_ncc_score: float = Field(
        default=0.65,
        description="Minimum Normalized Cross-Correlation on stable invariant patches"
    )
    subpixel_refinement: bool = Field(default=True, description="Apply gradient subpixel peak interpolation")


class QualityMaskConfig(BaseModel):
    cloud_threshold: float = Field(default=0.35, ge=0.0, le=1.0, description="Cloud probability threshold")
    cloud_shadow_threshold: float = Field(default=0.30, ge=0.0, le=1.0, description="Cloud shadow spectral threshold")
    ndvi_vegetation_threshold: float = Field(default=0.65, description="NDVI threshold for dense canopy occlusion")
    water_ndwi_threshold: float = Field(default=0.10, description="NDWI threshold for open water bodies")
    snr_estimation: bool = Field(default=True, description="Compute Signal-to-Noise Ratio for each acquisition")
    blur_estimation: bool = Field(default=True, description="Compute Laplacian variance blur score")


class EnhancementConfig(BaseModel):
    method: Literal["RAW", "DENOISED", "DEBLURRED", "SUPER_RESOLVED", "ENHANCED_AND_DENOISED"] = Field(
        default="RAW",
        description="Enhancement policy applied symmetrically to T1 and T2"
    )
    model_name: Optional[str] = Field(default="restormer", description="Deep enhancement model architecture")
    device: str = Field(default="cuda", description="Inference device for enhancement model")


class SegmentationConfig(BaseModel):
    architecture: Literal["segformer", "deeplabv3p", "unet_convnext", "samgeo", "mask2former"] = Field(
        default="segformer",
        description="Semantic segmentation neural architecture"
    )
    backbone: str = Field(default="mit_b4", description="Encoder backbone network")
    weights_path: Optional[str] = Field(default=None, description="Pretrained model weights filepath")
    patch_size: int = Field(default=512, ge=128, le=2048, description="Inference tile window size")
    stride: int = Field(default=384, ge=64, le=2048, description="Inference tile step stride (overlap = patch - stride)")
    batch_size: int = Field(default=4, ge=1, description="Tile batch size during inference")
    probability_threshold: float = Field(default=0.50, ge=0.0, le=1.0, description="Binary road threshold")
    use_gaussian_spline: bool = Field(default=True, description="Apply 2D Gaussian weighting across patch overlaps")
    use_amp: bool = Field(default=True, description="Use automatic mixed precision (FP16)")


class GeometryWidthConfig(BaseModel):
    target_road_min_width_m: float = Field(
        default=6.096,
        description="Target civil road physical width threshold in meters (20 feet)"
    )
    min_road_segment_length_m: float = Field(
        default=12.0,
        description="Minimum topological segment length in meters to filter noise specks"
    )
    cross_section_spacing_px: int = Field(
        default=2,
        ge=1,
        description="Pixel spacing along skeleton for perpendicular cross-section width sampling"
    )
    cross_section_search_radius_m: float = Field(
        default=25.0,
        description="Maximum perpendicular half-profile search distance in meters"
    )
    skeleton_prune_iterations: int = Field(
        default=5,
        description="Number of skeleton spur-pruning passes"
    )


class ChangeDetectionConfig(BaseModel):
    primary_method: Literal["road_aware_graph", "changeformer", "bit", "open_cd_changer", "hybrid"] = Field(
        default="road_aware_graph",
        description="Primary change detection engine"
    )
    buffer_tolerance_m: float = Field(
        default=3.0,
        description="Centerline spatial buffer tolerance for persistent road matching"
    )
    min_widening_delta_m: float = Field(
        default=1.5,
        description="Minimum width delta in meters required to classify ROAD_WIDENING"
    )
    hausdorff_distance_threshold_m: float = Field(
        default=4.0,
        description="Maximum Hausdorff centerline distance for matched road segments"
    )
    min_change_length_m: float = Field(
        default=15.0,
        description="Minimum length of contiguous changed road feature to accept"
    )


class ExportConfig(BaseModel):
    export_geopackage: bool = Field(default=True, description="Export OGC GeoPackage vector layers")
    export_geotiff_masks: bool = Field(default=True, description="Export aligned GeoTIFF road & change masks")
    export_probability_rasters: bool = Field(default=True, description="Export floating-point probability rasters")
    export_qgis_project: bool = Field(default=True, description="Generate stylized QGIS .qgs project file")
    export_json_reports: bool = Field(default=True, description="Generate audit & QA JSON reports")
    export_csv_metrics: bool = Field(default=True, description="Generate research metrics summary CSV")


class PipelineConfig(BaseModel):
    general: GeneralConfig = Field(default_factory=GeneralConfig)
    harmonization: HarmonizationConfig = Field(default_factory=HarmonizationConfig)
    registration: RegistrationConfig = Field(default_factory=RegistrationConfig)
    quality: QualityMaskConfig = Field(default_factory=QualityMaskConfig)
    enhancement: EnhancementConfig = Field(default_factory=EnhancementConfig)
    segmentation: SegmentationConfig = Field(default_factory=SegmentationConfig)
    geometry: GeometryWidthConfig = Field(default_factory=GeometryWidthConfig)
    change: ChangeDetectionConfig = Field(default_factory=ChangeDetectionConfig)
    export: ExportConfig = Field(default_factory=ExportConfig)
