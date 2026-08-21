# GeoRoadAI: Complete File Contribution & Architecture Guide

This document provides a comprehensive technical reference detailing the purpose, responsibility, inputs, outputs, and architectural contribution of every file in the **GeoRoadAI** codebase.

---

## 1. High-Level Pipeline Contribution Matrix

| Pipeline Stage | Primary Files | Contribution to the Project |
| :--- | :--- | :--- |
| **Pipeline Orchestrator** | [`src/georoadai/pipeline.py`](file:///d:/het%20project/het%20project/src/georoadai/pipeline.py) | Coordinates the complete 8-stage end-to-end analysis workflow. |
| **CLI & User Interface** | [`src/georoadai/cli/main.py`](file:///d:/het%20project/het%20project/src/georoadai/cli/main.py) | Provides terminal commands (`info`, `quality`, `segment`, `compare`, `analyze`, `demo`, `convert`, `convert-all`). |
| **Metadata & GSD Intelligence** | [`src/georoadai/core/metadata.py`](file:///d:/het%20project/het%20project/src/georoadai/core/metadata.py), [`gsd.py`](file:///d:/het%20project/het%20project/src/georoadai/core/gsd.py), [`crs.py`](file:///d:/het%20project/het%20project/src/georoadai/core/crs.py) | Extracts raster georeferencing, exact metric GSD, and calculates resolvability for $\ge 20\text{ ft}$ ($6.096\text{ m}$) civil roads. |
| **Bitemporal Compatibility** | [`src/georoadai/core/compatibility.py`](file:///d:/het%20project/het%20project/src/georoadai/core/compatibility.py) | Evaluates baseline interval, resolution disparity, and solar/seasonal risk scores. |
| **Harmonization (CAG)** | [`src/georoadai/harmonization/footprint.py`](file:///d:/het%20project/het%20project/src/georoadai/harmonization/footprint.py), [`grid.py`](file:///d:/het%20project/het%20project/src/georoadai/harmonization/grid.py) | Computes geometric footprint intersection and reprojects rasters to a Common Analysis Grid. |
| **Photogrammetric Co-Registration** | [`src/georoadai/registration/engine.py`](file:///d:/het%20project/het%20project/src/georoadai/registration/engine.py) | Extracts invariant tie-points (LoFTR/SIFT) to align T2 to T1 with sub-pixel affine transformations; calculates RMSE and NCC. |
| **Quality & Occlusion Auditing** | [`src/georoadai/quality/detector.py`](file:///d:/het%20project/het%20project/src/georoadai/quality/detector.py) | Calculates Laplacian blur, SNR, cloud masks, cloud shadow masks, and canopy masks to prevent false change alarms. |
| **Semantic Road Segmentation** | [`src/georoadai/segmentation/model_adapter.py`](file:///d:/het%20project/het%20project/src/georoadai/segmentation/model_adapter.py), [`tiling.py`](file:///d:/het%20project/het%20project/src/georoadai/segmentation/tiling.py) | Runs tiled sliding window inference (SegFormer `mit_b4`) with 2D Gaussian spline blending across tile borders. |
| **Width Estimation & Vectorization** | [`src/georoadai/geometry/width_estimator.py`](file:///d:/het%20project/het%20project/src/georoadai/geometry/width_estimator.py), [`skeleton.py`](file:///d:/het%20project/het%20project/src/georoadai/geometry/skeleton.py), [`src/georoadai/network/vectorizer.py`](file:///d:/het%20project/het%20project/src/georoadai/network/vectorizer.py) | Computes Euclidean Distance Transform (EDT), extracts medial skeletons and cross-sections, and generates vector centerlines with metric widths. |
| **Road Change Detection** | [`src/georoadai/change/detector.py`](file:///d:/het%20project/het%20project/src/georoadai/change/detector.py), [`topology.py`](file:///d:/het%20project/het%20project/src/georoadai/network/topology.py) | Classifies road changes (`NEW_ROAD`, `ROAD_WIDENING`, `REMOVED_ROAD`, `NO_CHANGE`) with strict occlusion safety rules. |
| **GIS Export & JPEG Conversion** | [`src/georoadai/export/raster_converter.py`](file:///d:/het%20project/het%20project/src/georoadai/export/raster_converter.py), [`report_generator.py`](file:///d:/het%20project/het%20project/src/georoadai/export/report_generator.py), [`qgis_project.py`](file:///d:/het%20project/het%20project/src/georoadai/export/qgis_project.py) | Auto-converts result GeoTIFFs to high-quality JPEGs, builds interactive standalone HTML reports, and styles QGIS `.qgs` projects. |
| **Synthetic Demo Generator** | [`src/georoadai/demo/synthetic.py`](file:///d:/het%20project/het%20project/src/georoadai/demo/synthetic.py) | Generates synthetic georeferenced before/after GeoTIFF pairs with ground truth roads, widenings, and simulated clouds for offline validation. |

---

## 2. Detailed File Contributions

### Root Configuration & Build Files

#### [`README.md`](file:///d:/het%20project/het%20project/README.md)
* **Purpose**: Primary documentation for the repository.
* **Contribution**: Explains quick installation, fast demo mode, CLI commands, output directory layout, QGIS inspection workflow, and scientific limitations.

#### [`pyproject.toml`](file:///d:/het%20project/het%20project/pyproject.toml) & [`setup.py`](file:///d:/het%20project/het%20project/setup.py)
* **Purpose**: Modern Python packaging specifications (PEP 517 / PEP 621).
* **Contribution**: Defines package metadata, dependencies, build system, and CLI entry points (`georoad` and `georoadai`).

#### [`requirements.txt`](file:///d:/het%20project/het%20project/requirements.txt)
* **Purpose**: Standard pip dependency pin list.
* **Contribution**: Lists exact versions for geospatial tools (`rasterio`, `geopandas`, `shapely`, `fiona`, `pyproj`), computer vision (`opencv-python`, `scikit-image`, `scipy`), CLI libraries (`typer`, `rich`, `pydantic`), and testing tools (`pytest`).

#### [`configs/default.yaml`](file:///d:/het%20project/het%20project/configs/default.yaml)
* **Purpose**: Master configuration file for production runs.
* **Contribution**: Configures pipeline execution parameters including registration thresholds (LoFTR, RMSE max $\le 1.5\text{ px}$), quality thresholds (cloud $\le 0.35$), segmentation hyperparameters (SegFormer `mit_b4`, tile size $512 \times 512$, stride $384$), target road width threshold ($6.096\text{ m}$), and export toggles.

---

### Core Geospatial Engine (`src/georoadai/core/`)

#### [`src/georoadai/core/metadata.py`](file:///d:/het%20project/het%20project/src/georoadai/core/metadata.py)
* **Purpose**: Metadata extraction and provenance intelligence.
* **Key Functions**: `extract_raster_metadata()`, `save_metadata_json()`
* **Contribution**: Reads spatial boundaries, pixel bit depth, band counts, CRS, geotransform, and acquisition dates from raw GeoTIFF headers. Tags each property with provenance status (`AVAILABLE`, `DERIVED`, `NOT_AVAILABLE`).

#### [`src/georoadai/core/gsd.py`](file:///d:/het%20project/het%20project/src/georoadai/core/gsd.py)
* **Purpose**: Metric Ground Sample Distance computation and resolvability analysis.
* **Key Functions**: `calculate_gsd()`, `classify_road_feasibility()`
* **Contribution**: Calculates true ground meter spacing per pixel. Computes how many pixels span a $20\text{ ft}$ ($6.096\text{ m}$) road and categorizes feasibility (`OPTIMAL`, `VERY_GOOD`, `ACCEPTABLE`, `MARGINAL`, `INADEQUATE`).

#### [`src/georoadai/core/crs.py`](file:///d:/het%20project/het%20project/src/georoadai/core/crs.py)
* **Purpose**: Coordinate Reference System resolution and UTM auto-projection.
* **Key Functions**: `derive_optimal_utm_epsg()`, `validate_crs()`
* **Contribution**: Determines the correct projected metric UTM zone based on scene geographic coordinates (lon/lat centroid) to enable accurate distance/width measurements in meters.

#### [`src/georoadai/core/compatibility.py`](file:///d:/het%20project/het%20project/src/georoadai/core/compatibility.py)
* **Purpose**: Bitemporal scene pairing compatibility auditor.
* **Key Functions**: `evaluate_temporal_compatibility()`, `save_compatibility_report()`
* **Contribution**: Computes GSD ratio, temporal baseline interval, and seasonal disparity between T1 and T2 images. Generates a risk score ($0\text{--}100$) and issues warnings for mismatched sensors.

#### [`src/georoadai/core/types.py`](file:///d:/het%20project/het%20project/src/georoadai/core/types.py)
* **Purpose**: Centralized domain models, enums, and constants.
* **Contribution**: Defines enumerations such as `RoadClass` (`TARGET_ROAD`, `NON_TARGET_ROAD`), `ChangeType` (`NEW_ROAD`, `ROAD_WIDENING`, `ROAD_EXTENSION`, `REMOVED_ROAD`, `NO_CHANGE`, `OCCLUDED`), `RegistrationStatus`, `AcceptanceStatus`, and sets constant `TARGET_ROAD_MIN_WIDTH_METERS = 6.096`.

---

### Geospatial Harmonization (`src/georoadai/harmonization/`)

#### [`src/georoadai/harmonization/footprint.py`](file:///d:/het%20project/het%20project/src/georoadai/harmonization/footprint.py)
* **Purpose**: Spatial overlap and bounding polygon intersection engine.
* **Key Functions**: `compute_footprint_intersection()`
* **Contribution**: Calculates the shared bounding polygon between T1 and T2 scenes in projected metric coordinates and determines overlap percentage.

#### [`src/georoadai/harmonization/grid.py`](file:///d:/het%20project/het%20project/src/georoadai/harmonization/grid.py)
* **Purpose**: Common Analysis Grid (CAG) creation and raster resampling.
* **Key Functions**: `create_common_analysis_grid()`, `reproject_raster_to_grid()`
* **Contribution**: Aligns differing spatial bounds and pixel resolutions to a uniform geographic extent and uniform pixel grid using area-averaging / bilinear interpolation.

---

### Photogrammetric Registration (`src/georoadai/registration/`)

#### [`src/georoadai/registration/engine.py`](file:///d:/het%20project/het%20project/src/georoadai/registration/engine.py)
* **Purpose**: Sub-pixel image co-registration and tie-point alignment.
* **Key Functions**: `register_images()`, `save_registration_report()`
* **Contribution**: Extracts feature tie-points (SIFT / LoFTR), computes affine transformation matrices with RANSAC outlier filtering, warps T2 onto T1, and validates registration using RMSE (pixels & meters) and Normalized Cross-Correlation (NCC).

---

### Quality & Occlusion Auditing (`src/georoadai/quality/` & `enhancement/`)

#### [`src/georoadai/quality/detector.py`](file:///d:/het%20project/het%20project/src/georoadai/quality/detector.py)
* **Purpose**: Radiometric quality assessment and multi-layer occlusion masking.
* **Key Functions**: `assess_image_quality()`, `detect_clouds()`, `detect_shadows()`, `detect_tree_canopy()`
* **Contribution**: Computes Laplacian blur score and SNR, and outputs binary GeoTIFF masks for clouds, cloud shadows, and dense tree canopies. Essential for ensuring occluded roads are not misclassified as removed infrastructure.

#### [`src/georoadai/enhancement/`](file:///d:/het%20project/het%20project/src/georoadai/enhancement/) (`base.py`, `deblur.py`, `denoiser.py`, `policy.py`)
* **Purpose**: Optional symmetric image restoration filters and enhancement safety policy.
* **Contribution**: Enforces explicit scientific policies that super-resolution and filtering must not fabricate physical road geometries.

---

### Semantic Segmentation (`src/georoadai/segmentation/` & `models/segmentation/`)

#### [`src/georoadai/segmentation/model_adapter.py`](file:///d:/het%20project/het%20project/src/georoadai/segmentation/model_adapter.py)
* **Purpose**: Abstraction layer for neural segmentation models.
* **Key Functions**: `get_segmenter()`, `BaseRoadSegmenter`
* **Contribution**: Provides a unified inference interface for SegFormer, UNet, and D-LinkNet backbones. Automatically handles input normalization and model execution.

#### [`src/georoadai/segmentation/tiling.py`](file:///d:/het%20project/het%20project/src/georoadai/segmentation/tiling.py)
* **Purpose**: Large raster sliding window inference with Gaussian spline blending.
* **Key Functions**: `segment_large_raster()`, `generate_2d_gaussian_window()`, `clean_binary_road_mask()`
* **Contribution**: Enables processing of arbitrarily large rasters ($8\text{K} \times 8\text{K}$, $20\text{K} \times 20\text{K}$) without GPU out-of-memory errors by sliding overlapped windows and smoothly blending tile boundaries with 2D Gaussian weights. Produces continuous probability rasters and clean binary road masks.

#### [`models/segmentation/`](file:///d:/het%20project/het%20project/models/segmentation/) (`model_loader.py`, `segformer.py`, `unet.py`)
* **Purpose**: PyTorch deep learning neural network architectures and weights loaders.
* **Contribution**: Provides model definition stubs and loader helpers for road segmentation backbones.

---

### Geometry, Skeletonization & Width Estimation (`src/georoadai/geometry/`)

#### [`src/georoadai/geometry/width_estimator.py`](file:///d:/het%20project/het%20project/src/georoadai/geometry/width_estimator.py)
* **Purpose**: Metric physical road width estimation engine.
* **Key Functions**: `compute_euclidean_distance_transform()`, `estimate_segment_widths()`
* **Contribution**: Computes Euclidean Distance Transform (EDT) on binary road masks, determines local road half-widths ($W \approx 2 \times d_{\text{boundary}}$) in true meters, and tags segments meeting the $20\text{ ft}$ ($6.096\text{ m}$) threshold.

#### [`src/georoadai/geometry/skeleton.py`](file:///d:/het%20project/het%20project/src/georoadai/geometry/skeleton.py)
* **Purpose**: Morphological thinning and medial axis skeletonization.
* **Key Functions**: `extract_medial_skeleton()`, `prune_spurs()`
* **Contribution**: Reduces 2D road surface masks into 1-pixel-wide centerline networks while pruning small spurious branches and artifacts.

---

### Road Topology & Vectorization (`src/georoadai/network/`)

#### [`src/georoadai/network/vectorizer.py`](file:///d:/het%20project/het%20project/src/georoadai/network/vectorizer.py)
* **Purpose**: Raster skeleton to GIS vector network converter.
* **Key Functions**: `vectorize_road_mask()`
* **Contribution**: Converts 1-pixel raster skeletons into Shapely `LineString` geometries, maps pixel coordinates into georeferenced CRS coordinates, samples physical road widths along each segment, and exports OGC GeoPackage (`.gpkg`) and GeoJSON (`.geojson`) vector layers.

#### [`src/georoadai/network/topology.py`](file:///d:/het%20project/het%20project/src/georoadai/network/topology.py)
* **Purpose**: Topological road network graph analysis and APLS metric calculation.
* **Key Functions**: `build_road_graph()`, `compute_apls()`
* **Contribution**: Constructs NetworkX spatial road graphs from LineString geometries and calculates Average Path Length Similarity (APLS) to measure topological network fidelity.

---

### Change Detection & Verification (`src/georoadai/change/` & `models/change_detection/`)

#### [`src/georoadai/change/detector.py`](file:///d:/het%20project/het%20project/src/georoadai/change/detector.py)
* **Purpose**: Road-aware temporal change detection and safety rule enforcement.
* **Key Functions**: `detect_road_changes()`, `generate_change_mask_raster()`
* **Contribution**:
  * Performs topological buffer matching and Hausdorff centerline diffing between T1 and T2 road vectors.
  * Classifies changes into `NEW_ROAD`, `ROAD_WIDENING`, `ROAD_EXTENSION`, `REMOVED_ROAD`, `NO_CHANGE`.
  * Enforces strict occlusion safety rules: if a road disappears in T2 but overlaps with cloud, shadow, or tree canopy, it is classified as `OCCLUDED` / `UNCERTAIN` to prevent false infrastructure removal alarms.
  * Generates an 8-bit classified raster change map (`change_mask.tif`) and automatically converts it to a color-mapped preview JPEG (`change_mask.jpg`).

#### [`src/georoadai/change/changeformer.py`](file:///d:/het%20project/het%20project/src/georoadai/change/changeformer.py)
* **Purpose**: Bitemporal transformer change detection adapter.
* **Contribution**: Provides an interface for deep learning Siamese bitemporal difference models.

---

### Export, Reporting & Raster Conversion (`src/georoadai/export/`)

#### [`src/georoadai/export/raster_converter.py`](file:///d:/het%20project/het%20project/src/georoadai/export/raster_converter.py)
* **Purpose**: Automated GeoTIFF to JPEG conversion engine.
* **Key Functions**: `convert_geotiff_to_jpg()`, `convert_directory_tifs_to_jpg()`
* **Contribution**:
  * Converts multi-band satellite rasters to true-color RGB JPEGs with percentile contrast stretching.
  * Converts 8-bit classified change rasters (`change_mask.tif`) into semantic colored JPEGs (Green for New Road, Red for Removed, Silver for Unchanged, Amber for Occluded).
  * Converts binary masks and probability rasters into high-quality grayscale/heatmap JPEGs.
  * Provides directory-wide batch conversion.

#### [`src/georoadai/export/report_generator.py`](file:///d:/het%20project/het%20project/src/georoadai/export/report_generator.py)
* **Purpose**: Standalone executive HTML audit and change report generator.
* **Key Functions**: `generate_html_report()`
* **Contribution**: Compiles metadata, compatibility scores, registration RMSE, quality audits, change metrics, and engineering disclosures into a self-contained, responsive HTML report (`report.html`).

#### [`src/georoadai/export/qgis_project.py`](file:///d:/het%20project/het%20project/src/georoadai/export/qgis_project.py)
* **Purpose**: QGIS project file generator.
* **Key Functions**: `generate_qgis_project_file()`
* **Contribution**: Produces a pre-styled `.qgs` XML project file so analysts can open all generated vector and raster layers in QGIS with one click.

---

### Pipeline Orchestration & CLI (`src/georoadai/` & `src/georoad_ai/`)

#### [`src/georoadai/pipeline.py`](file:///d:/het%20project/het%20project/src/georoadai/pipeline.py)
* **Purpose**: End-to-end pipeline orchestrator.
* **Key Functions**: `run_georoad_analysis()`
* **Contribution**: Executes all 8 stages sequentially: metadata inspection $\to$ compatibility evaluation $\to$ harmonization (CAG) $\to$ photogrammetric co-registration $\to$ quality audit $\to$ semantic segmentation $\to$ width estimation & vectorization $\to$ topological change detection, automatic TIFF-to-JPEG conversion, and HTML report generation.

#### [`src/georoadai/cli/main.py`](file:///d:/het%20project/het%20project/src/georoadai/cli/main.py)
* **Purpose**: Main Typer-based Command-Line Interface.
* **Key Commands**:
  * `info`: Inspect GSD and resolvability of a raster.
  * `quality`: Audit radiometric quality, clouds, and blur.
  * `segment`: Run windowed road segmentation on a single image.
  * `compare`: Compare two road vector networks.
  * `analyze`: Run full end-to-end pipeline on bitemporal pair.
  * `demo`: Execute synthetic demo with zero external downloads.
  * `convert`: Convert an individual GeoTIFF to JPEG.
  * `convert-all`: Batch convert all GeoTIFFs in a folder to JPEGs.
  * `qgis`: Generate QGIS `.qgs` workspace.
  * `stress-test`: Run registration shift error sweeps.

#### [`src/georoad_ai/cli.py`](file:///d:/het%20project/het%20project/src/georoad_ai/cli.py)
* **Purpose**: Namespace forwarding wrapper for the CLI.
* **Contribution**: Ensures compatibility whether running `python -m georoadai.cli` or `python -m georoad_ai.cli`.

---

### Synthetic Demo & Research Benchmarking (`src/georoadai/demo/` & `research/`)

#### [`src/georoadai/demo/synthetic.py`](file:///d:/het%20project/het%20project/src/georoadai/demo/synthetic.py)
* **Purpose**: Zero-download synthetic bitemporal scene generator.
* **Key Functions**: `generate_synthetic_road_scene()`
* **Contribution**: Creates paired before/after GeoTIFF rasters with known ground-truth roads, widened sections, new branch roads, and simulated clouds/shadows for automated testing and demonstrations.

#### [`src/georoadai/research/stress_tests.py`](file:///d:/het%20project/het%20project/src/georoadai/research/stress_tests.py)
* **Purpose**: Misregistration sensitivity and resolution degradation test sweeps.
* **Key Functions**: `run_registration_error_sweep()`
* **Contribution**: Quantifies change detection error rates when intentional spatial shifts ($0.0\text{ to }5.0\text{ pixels}$) are injected into aligned imagery.

#### [`src/georoadai/research/metrics.py`](file:///d:/het%20project/het%20project/src/georoadai/research/metrics.py)
* **Purpose**: Research-grade change detection evaluation metrics.
* **Contribution**: Computes spatial buffer precision, recall, F1-score, and length-weighted change accuracy.

#### [`src/georoadai/research/ablations.py`](file:///d:/het%20project/het%20project/src/georoadai/research/ablations.py)
* **Purpose**: Ablation study harness.
* **Contribution**: Evaluates the incremental benefit of registration, cloud masking, Gaussian blending, and width thresholding.

---

### Configuration Management & Schemas (`src/georoadai/config/` & `schemas/`)

#### [`src/georoadai/config/loader.py`](file:///d:/het%20project/het%20project/src/georoadai/config/loader.py) & [`schema.py`](file:///d:/het%20project/het%20project/src/georoadai/config/schema.py)
* **Purpose**: YAML configuration loading and strict Pydantic V2 validation.
* **Contribution**: Validates configuration parameters and supplies safe defaults.

#### [`schemas/`](file:///d:/het%20project/het%20project/schemas/) (`metadata_schema.json`, `config_schema.json`, `audit_report_schema.json`, `change_feature_schema.json`)
* **Purpose**: Standardized JSON schemas.
* **Contribution**: Guarantees contract compatibility for exported JSON metadata, change features, and audit reports.

---

### Automated Test Suite (`tests/`)

#### [`tests/conftest.py`](file:///d:/het%20project/het%20project/tests/conftest.py)
* **Purpose**: Global pytest configuration and shared fixtures.
* **Contribution**: Sets up temporary test paths, synthetic scene generators, and raster helpers.

#### [`tests/unit/test_gsd.py`](file:///d:/het%20project/het%20project/tests/unit/test_gsd.py)
* **Purpose**: Unit tests for GSD calculation and road resolvability classifications.

#### [`tests/unit/test_footprint.py`](file:///d:/het%20project/het%20project/tests/unit/test_footprint.py)
* **Purpose**: Unit tests for footprint intersection, area calculation, and UTM zone selection.

#### [`tests/unit/test_width_estimator.py`](file:///d:/het%20project/het%20project/tests/unit/test_width_estimator.py)
* **Purpose**: Unit tests for Euclidean Distance Transforms and morphological cross-section road width extraction.

#### [`tests/unit/test_change_detector.py`](file:///d:/het%20project/het%20project/tests/unit/test_change_detector.py)
* **Purpose**: Unit tests for topological change classification and occlusion safety rule validation.

#### [`tests/unit/test_raster_converter.py`](file:///d:/het%20project/het%20project/tests/unit/test_raster_converter.py)
* **Purpose**: Unit tests for GeoTIFF to JPEG conversion across multi-band, binary mask, probability raster, and semantic change maps.

#### [`tests/integration/test_end_to_end.py`](file:///d:/het%20project/het%20project/tests/integration/test_end_to_end.py)
* **Purpose**: Full end-to-end integration test.
* **Contribution**: Runs the complete pipeline on synthetic bitemporal scenes and validates all output rasters, vectors, JSON summaries, and HTML reports.

---

### Documentation Library (`docs/`)

* [`docs/architecture.md`](file:///d:/het%20project/het%20project/docs/architecture.md): Deep-dive photogrammetric, neural, and topological system architecture document.
* [`docs/repository_map.md`](file:///d:/het%20project/het%20project/docs/repository_map.md): High-level code map and directory hierarchy.
* [`docs/registration_strategy.md`](file:///d:/het%20project/het%20project/docs/registration_strategy.md): Photogrammetric co-registration, LoFTR tie-points, and error propagation analysis.
* [`docs/satellite_selection.md`](file:///d:/het%20project/het%20project/docs/satellite_selection.md): Sensor trade-offs (WorldView, PlanetScope, Sentinel-2) and GSD resolvability constraints.
* [`docs/data_requirements.md`](file:///d:/het%20project/het%20project/docs/data_requirements.md): Ingestion guidelines for multi-temporal GeoTIFFs.
* [`docs/research_questions.md`](file:///d:/het%20project/het%20project/docs/research_questions.md): Scientific research hypotheses and validation methodologies.
* [`docs/experiment_matrix.md`](file:///d:/het%20project/het%20project/docs/experiment_matrix.md): Evaluation matrix for model ablations and stress test sweeps.
* [`docs/model_selection.md`](file:///d:/het%20project/het%20project/docs/model_selection.md): Segmentation architecture selection rationales (SegFormer vs. UNet vs. D-LinkNet).
* [`docs/test_architecture.md`](file:///d:/het%20project/het%20project/docs/test_architecture.md): Automated verification framework design.
