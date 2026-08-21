# GeoRoadAI: Repository Map & Software Architecture

## 1. Directory Tree & Component Responsibilities

```
georoadai/
├── configs/                          # Experiment & operational configuration presets
│   ├── default.yaml                  # Standard production pipeline parameters
│   ├── high_res_vhr.yaml             # Sub-half-meter VHR processing configuration
│   ├── cross_sensor.yaml             # Multi-sensor harmonization parameters
│   ├── ablation_study.yaml           # Full ablation suite configuration
│   └── stress_testing.yaml           # Registration & resolution stress test parameters
│
├── docs/                             # Deep technical specifications & research designs
│   ├── architecture.md               # End-to-end system architecture & mathematical formulation
│   ├── research_questions.md         # Primary and secondary scientific questions & hypotheses
│   ├── data_requirements.md          # Dataset schema, annotations, and spatial split protocols
│   ├── satellite_selection.md        # Comprehensive satellite & sensor resolvability matrix
│   ├── registration_strategy.md      # Photogrammetric co-registration & QA gate design
│   ├── model_selection.md            # Deep learning segmentation & change model comparative matrix
│   ├── experiment_matrix.md          # Empirical benchmarks, ablations & stress-test sweeps
│   ├── repository_map.md             # Complete codebase directory map & module boundaries
│   └── test_architecture.md          # Test hierarchy, synthetic generators & validation harness
│
├── schemas/                          # Formal JSON & Pydantic validation schemas
│   ├── config_schema.json            # JSON schema for pipeline configuration
│   ├── metadata_schema.json          # Standardized satellite metadata schema
│   ├── change_feature_schema.json    # GeoJSON schema for vector road change entities
│   └── audit_report_schema.json      # Structured JSON schema for execution QA reports
│
├── src/
│   └── georoadai/                    # Core Python package root
│       ├── __init__.py               # Package version and high-level exports
│       │
│       ├── config/                   # Configuration management
│       │   ├── __init__.py
│       │   ├── schema.py             # Pydantic v2 configuration schema classes
│       │   └── loader.py             # YAML parsing, validation, and environment overrides
│       │
│       ├── core/                     # Fundamental geospatial & geodetic foundations
│       │   ├── __init__.py
│       │   ├── types.py              # Strong typing, enums (RoadClass, ChangeType, QualityStatus)
│       │   ├── metadata.py           # GDAL/Rasterio metadata extraction & provenance tagger
│       │   ├── crs.py                # Geodesic projections, UTM auto-selection & metric transformations
│       │   ├── gsd.py                # Exact metric GSD calculator & target road feasibility analyzer
│       │   └── compatibility.py      # Bitemporal compatibility engine & multi-factor risk scorer
│       │
│       ├── harmonization/            # Spatial alignment & analysis grid formulation
│       │   ├── __init__.py
│       │   ├── footprint.py          # Footprint polygon generation, intersection & spatial bounds
│       │   ├── grid.py               # Common Analysis Grid (CAG) constructor & raster alignment
│       │   └── resample.py           # Anti-aliased, area-weighted, and Lanczos spatial resampling
│       │
│       ├── registration/             # High-precision photogrammetric co-registration
│       │   ├── __init__.py
│       │   ├── base.py               # Base abstract class for registration engines
│       │   ├── phase_correlation.py  # Frequency-domain Fourier translation & scale estimator
│       │   ├── feature_matcher.py    # LoFTR / SuperPoint / SIFT invariant tie-point extractor
│       │   ├── geometric_model.py    # RANSAC / MAGSAC++ Affine, Homography & TPS estimators
│       │   └── validator.py          # Registration QA gate, tie-point RMSE & invariant patch NCC
│       │
│       ├── quality/                  # Radiometric assessment & multi-layer occlusion masks
│       │   ├── __init__.py
│       │   ├── cloud_mask.py         # Fmask spectral thresholding & cloud shadow projector
│       │   ├── shadow_mask.py        # Radiometric & morphological shadow disentanglement
│       │   ├── occlusion.py          # Canopy, water, and terrain occlusion classifier
│       │   └── metrics.py            # Image SNR, blur index, contrast, and illumination consistency
│       │
│       ├── enhancement/              # Symmetric restorative image processing
│       │   ├── __init__.py
│       │   ├── base.py               # Base enhancement interface
│       │   ├── denoiser.py           # Restormer / BM3D edge-preserving denoising
│       │   ├── deblur.py             # SwinIR spatial deblurring
│       │   └── policy.py             # Symmetric application policy & parameter audit logger
│       │
│       ├── segmentation/             # Semantic road surface probability extraction
│       │   ├── __init__.py
│       │   ├── base.py               # Abstract segmenter class & tiled window manager
│       │   ├── segformer.py          # SegFormer (MiT-B4) hierarchical transformer wrapper
│       │   ├── deeplab.py            # DeepLabV3+ ResNet-101 / Swin baseline
│       │   ├── samgeo.py             # Segment Anything (SAM-2 / SamGeo) refinement engine
│       │   └── tiling.py             # Overlapped window sliding & 2D Gaussian spline stitcher
│       │
│       ├── geometry/                 # Physical morphology & metric width estimation
│       │   ├── __init__.py
│       │   ├── skeleton.py           # Topology-preserving medial axis thinning & graph nodes
│       │   ├── distance_transform.py # Metric Euclidean Distance Transform (EDT)
│       │   └── width_estimator.py    # Perpendicular cross-section profiling & width statistics
│       │
│       ├── network/                  # Planar road graph & topological modeling
│       │   ├── __init__.py
│       │   ├── graph_builder.py      # Spatial NetworkX graph constructor from skeleton
│       │   ├── vectorizer.py         # Shapely/GeoPandas LineString centerline builder
│       │   └── topology.py           # Degree analysis, junction classifier & APLS routing
│       │
│       ├── change/                   # Road-aware & direct bitemporal change detection
│       │   ├── __init__.py
│       │   ├── detector.py           # Road-aware topological matcher & multi-class tagger
│       │   ├── buffer_matching.py    # Spatial buffer IoU, Hausdorff distance & width delta
│       │   ├── direct_changeformer.py# ChangeFormer Siamese baseline model
│       │   ├── direct_bit.py         # Bitemporal Image Transformer (BIT) baseline model
│       │   └── acceptance.py         # Real-world acceptance logic (CONFIRMED, PROBABLE, UNCERTAIN)
│       │
│       ├── export/                   # GIS serialization & cartographic delivery
│       │   ├── __init__.py
│       │   ├── geopackage.py         # Layered OGC GeoPackage exporter (GPKG)
│       │   ├── geotiff.py            # Cloud Optimized GeoTIFF (COG) mask & probability exporter
│       │   ├── qgis_project.py       # Automated QGIS (.qgs) style template generator
│       │   └── reports.py            # Structured JSON / CSV scientific audit reporter
│       │
│       ├── research/                 # Scientific ablation & stress-testing harness
│       │   ├── __init__.py
│       │   ├── stress_tests.py       # Automated registration (0-10px) & resolution (0.3-10m) sweeps
│       │   ├── ablations.py          # Masking, spectral, and enhancement ablation orchestrator
│       │   ├── metrics.py            # SpaceNet APLS, IoU, F1, Completeness, Correctness, Width MAE
│       │   └── visualizer.py         # Publication-ready matplotlib comparison figures
│       │
│       └── cli/                      # Command-line interface
│           ├── __init__.py
│           ├── main.py               # Typer CLI application entrypoint
│           └── commands/             # Modular CLI subcommands (inspect, align, extract, compare, etc.)
│               ├── inspect.py
│               ├── align.py
│               ├── extract.py
│               ├── compare.py
│               ├── evaluate.py
│               └── report.py
│
├── tests/                            # Comprehensive testing suite
│   ├── conftest.py                   # Shared pytest fixtures, temporary directories, synthetic arrays
│   ├── fixtures/                     # Geospatial test data fixtures
│   │   ├── synthetic_geotiff.py      # Programmatic GeoTIFF generator with known road geometry
│   │   └── mock_metadata.py          # Standard mock satellite metadata payloads
│   │
│   ├── unit/                         # Unit tests (isolated module validation)
│   │   ├── test_metadata.py          # Metadata extraction & classification tests
│   │   ├── test_gsd.py               # Metric GSD & road feasibility calculations
│   │   ├── test_footprint.py         # Geometric overlap & intersection logic
│   │   ├── test_grid.py              # Common Analysis Grid alignment & resampling
│   │   ├── test_registration.py      # Phase correlation & tie-point matching tests
│   │   ├── test_quality.py           # Cloud & shadow mask generation tests
│   │   ├── test_width_estimator.py   # Medial axis & distance transform width calculations
│   │   ├── test_graph_builder.py     # Topological NetworkX graph extraction tests
│   │   └── test_change_detector.py   # Road-aware change classification tests
│   │
│   ├── integration/                  # End-to-end integration workflows
│   │   ├── test_synthetic_pipeline.py# Full pipeline on synthetic before/after GeoTIFF pairs
│   │   └── test_cli_execution.py     # CLI subcommand invocations
│   │
│   └── research/                     # Scientific stress test & ablation verification
│       ├── test_registration_stress.py # Injected translation perturbation validation
│       └── test_resolution_stress.py   # Multi-GSD downsampling response validation
│
├── pyproject.toml                    # Modern PEP 517/621 packaging & dependency manifest
├── README.md                         # Project overview, installation, and research summary
└── .gitignore                        # Git exclusion rules
```
