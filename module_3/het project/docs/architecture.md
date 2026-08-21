# GeoRoadAI: System Architecture & Technical Specification

## 1. Executive Scientific Overview

**GeoRoadAI** is a research-grade, production-oriented geospatial artificial intelligence framework designed for multi-temporal road change detection, physical width estimation, topological network reconstruction, and spatiotemporal validation from high-resolution optical satellite imagery.

The core scientific premise is that **roads are continuous, physical, topological civil infrastructure objects** rather than arbitrary pixel clusters. Consequently, valid road change detection must operate at the intersection of:
1. **Rigorous Photogrammetry & Geodesy**: Coordinate Reference System (CRS) transformations, Ground Sample Distance (GSD) harmonization, footprint intersection, and sub-pixel tie-point co-registration.
2. **Atmospheric & Quality Radiometry**: Cloud, shadow, haze, and occlusion disentanglement.
3. **Deep Semantic Segmentation**: Multi-scale spatial feature extraction (SegFormer, ConvNeXt-U-Net, SAM) yielding calibrated road surface probabilities.
4. **Physical Geospatial Morphology**: Medial axis skeletonization, Euclidean distance transforms, perpendicular metric cross-sections, and physical width classification (target threshold $\ge 6.096\text{ m}$ / $20\text{ ft}$).
5. **Topological Graph Comparison**: Graph matching, Hausdorff centerline distances, topological connectivity, buffer IoU, and width delta verification.
6. **Direct Deep Change Detection Baselines**: Transformer and difference-based networks (ChangeFormer, BIT, Open-CD Changer, SNUNet) evaluated against segmentation-first GIS methods.

---

## 2. End-to-End System Pipeline

```mermaid
flowchart TD
    subgraph Inputs ["1. Input Ingestion"]
        T1["Date 1 (Before) GeoTIFF/COG"]
        T2["Date 2 (After) GeoTIFF/COG"]
    end

    subgraph MetadataEng ["2. Metadata Intelligence & GSD Engine"]
        M1["Metadata Extraction (CRS, Affine, Sun/Sensor Geo)"]
        M2["Exact GSD Calculator (Metric Ground Projections)"]
        M3["Road Feasibility Assessment (≥ 6.096m resolving capacity)"]
    end

    subgraph GeoHarmonization ["3. Geospatial Harmonization"]
        F1["Footprint Intersection & Overlap Analysis"]
        C1["Temporal Compatibility Scorer (Sensor, Season, GSD, Sun)"]
        G1["Common Analysis Grid (CAG) Construction & Reprojection"]
    end

    subgraph Coregistration ["4. Photogrammetric Co-Registration"]
        R1["Multi-Scale Feature Matching (SuperPoint/LoFTR/SIFT)"]
        R2["RANSAC / Affine / Thin-Plate Spline Alignment"]
        R3["Registration Quality Gate (RMSE, CP Residuals, Shift)"]
    end

    subgraph QualityMasking ["5. Radiometric Quality & Occlusion Masking"]
        Q1["Cloud & Cloud Shadow Detection (Multispectral/Fmask)"]
        Q2["Vegetation Canopy & Building Shadow Disentanglement"]
        Q3["Per-Date Quality Metrics (SNR, Blur, Dynamic Range)"]
    end

    subgraph SegmentationEngine ["6. Semantic Road Segmentation"]
        S1["Tiled Inference with Overlap & Gaussian Windowing"]
        S2["Deep Backbones (SegFormer MiT-B4, DeepLabV3+, SAMGeo)"]
        S3["Calibrated Road Probability Maps (P_road(x,y))"]
    end

    subgraph MorphologicalWidth ["7. Physical Width & Geometry Engine"]
        W1["Medial Axis Skeletonization & Centerline Extraction"]
        W2["Euclidean Distance Transform & Perpendicular Profiling"]
        W3["Metric Width Estimation (Min, Mean, Median, Max)"]
        W4["Target Road Classification (Width >= 6.096m)"]
    end

    subgraph GraphTopology ["8. Topological Road Network Construction"]
        N1["Spatial Graph Builder (Nodes: Junctions/Termini, Edges: Segments)"]
        N2["Edge Attribution (Length, Width, Confidence, Visibility)"]
    end

    subgraph ChangeDetectionEngine ["9. Road-Aware Temporal Comparison"]
        CD1["Topological Subgraph Diffing & Centerline Distance"]
        CD2["Spatial Buffer IoU & Morphological Width Delta"]
        CD3["Multi-Class Change Tagging (NEW, REMOVED, EXTENDED, WIDENED)"]
        CD4["Direct CD Baselines (ChangeFormer, BIT, Changer)"]
    end

    subgraph DecisionAcceptance ["10. Real-World Acceptance & Uncertainty"]
        A1["Rule Engine: Quality + Occlusion + Width + Topology"]
        A2["Status Assignment (CONFIRMED, PROBABLE, UNCERTAIN, REJECTED)"]
    end

    subgraph GISResearchExport ["11. Geospatial & Research Outputs"]
        O1["GeoPackage (Vector Layers with Full Attribution)"]
        O2["Analysis GeoTIFFs (Masks, Probability, Change Rasters)"]
        O3["Audit Reports (JSON: Compatibility, Quality, Registration)"]
        O4["Scientific Research Metrics (CSV & QGIS Project)"]
    end

    T1 & T2 --> M1 --> M2 --> M3
    M3 --> F1 --> C1 --> G1
    G1 --> R1 --> R2 --> R3
    R3 --> Q1 & Q2 & Q3
    Q3 --> S1 --> S2 --> S3
    S3 --> W1 --> W2 --> W3 --> W4
    W4 --> N1 --> N2
    N2 --> CD1 & CD2 --> CD3
    G1 --> CD4
    CD3 & CD4 --> A1 --> A2
    A2 --> O1 & O2 & O3 & O4
```

---

## 3. Mathematical & Algorithmic Foundations

### 3.1 Ground Sample Distance (GSD) & Geodesic Transformation
For a raster with affine transform matrix $A = \begin{bmatrix} a & b & c \\ d & e & f \\ 0 & 0 & 1 \end{bmatrix}$ defined in a Projected Coordinate Reference System (e.g., UTM EPSG:326XX in meters):
$$\text{GSD}_x = \sqrt{a^2 + d^2}, \quad \text{GSD}_y = \sqrt{b^2 + e^2}$$

If the native CRS is Geographic (e.g., WGS84 EPSG:4326 in decimal degrees), pixel dimensions $(\Delta \lambda, \Delta \phi)$ are converted to ground metric distances at the raster centroid $(\lambda_0, \phi_0)$ via WGS84 ellipsoidal geodesics:
$$M(\phi_0) = \frac{a_e(1 - e^2)}{(1 - e^2 \sin^2 \phi_0)^{3/2}}, \quad N(\phi_0) = \frac{a_e}{\sqrt{1 - e^2 \sin^2 \phi_0}}$$
$$\text{GSD}_y = M(\phi_0) \cdot |\Delta \phi| \cdot \frac{\pi}{180}, \quad \text{GSD}_x = N(\phi_0) \cos(\phi_0) \cdot |\Delta \lambda| \cdot \frac{\pi}{180}$$
where $a_e = 6378137.0\text{ m}$ and first eccentricity squared $e^2 \approx 0.00669437999014$.

### 3.2 Resolvability Index ($R_{\text{target}}$)
For target road width $W_{\text{target}} = 6.096\text{ m}$:
$$N_{\text{pixels}} = \frac{W_{\text{target}}}{\text{GSD}_{\text{avg}}}$$
Feasibility categorization:
* $N_{\text{pixels}} < 1.0$ ($\text{GSD} > 6.1\text{m}$): **VERY_POOR** (Sub-pixel, physically unresolvable directly)
* $1.0 \le N_{\text{pixels}} < 2.0$ ($3.0\text{m} < \text{GSD} \le 6.1\text{m}$): **POOR** (Nyquist criterion violated, high aliasing)
* $2.0 \le N_{\text{pixels}} < 4.0$ ($1.5\text{m} < \text{GSD} \le 3.0\text{m}$): **DIFFICULT** (Boundary ambiguity $\pm 50\%$)
* $4.0 \le N_{\text{pixels}} < 7.0$ ($0.87\text{m} < \text{GSD} \le 1.5\text{m}$): **POTENTIALLY_DETECTABLE** (Acceptable for extraction)
* $7.0 \le N_{\text{pixels}} < 12.0$ ($0.5\text{m} < \text{GSD} \le 0.87\text{m}$): **GOOD** (Reliable width & centerline)
* $12.0 \le N_{\text{pixels}} < 20.0$ ($0.3\text{m} < \text{GSD} \le 0.5\text{m}$): **VERY_GOOD** (Sub-meter edge precision)
* $N_{\text{pixels}} \ge 20.0$ ($\text{GSD} \le 0.3\text{m}$): **EXCELLENT** (Photogrammetric fidelity)

### 3.3 Metric Road Width Estimation Algorithm
1. **Binary Morphological Road Mask**: $B(x,y) \in \{0, 1\}$ derived from probability $P(x,y) \ge \tau_{\text{seg}}$.
2. **Euclidean Distance Transform (EDT)**:
   $$D(x,y) = \min_{(u,v) \notin \text{Road}} \sqrt{(x-u)^2 + (y-v)^2} \cdot \text{GSD}$$
3. **Medial Axis Skeletonization**: Centerline graph $S(x,y) \in \{0, 1\}$ extracted via topology-preserving thinning (Guo-Hall / Lee algorithms).
4. **Half-Width Estimation**: For any point $(x_k, y_k) \in S$, the local road half-width is $D(x_k, y_k)$.
   $$\text{Local Width } W(x_k, y_k) = 2 \cdot D(x_k, y_k)$$
5. **Perpendicular Cross-Section Integration**: At skeleton vertices with tangent vector $\vec{t}_k = (\Delta x_k, \Delta y_k)$, construct normal profile line $\vec{n}_k = (-\Delta y_k, \Delta x_k)$. Sample the binary mask across $\vec{n}_k$ at sub-pixel steps to validate and refine $W(x_k, y_k)$.

### 3.4 Topological Graph Construction & Metric Matching
Let $\mathcal{G}_1 = (\mathcal{V}_1, \mathcal{E}_1)$ and $\mathcal{G}_2 = (\mathcal{V}_2, \mathcal{E}_2)$ be the spatial road graphs at $T_1$ and $T_2$.
Each edge $e = (v_i, v_j) \in \mathcal{E}$ has geometry $\Gamma_e(s)$, metric length $L(e)$, mean width $\bar{W}(e)$, confidence $C(e)$, and occlusion ratio $\mathcal{O}(e)$.

* **Centerline Buffer Overlap**: For edge $e_2 \in \mathcal{E}_2$, compute intersection with buffer $\mathcal{B}(\mathcal{E}_1, r_{\text{tol}})$, where $r_{\text{tol}} = \max(1.5 \cdot \text{GSD}, 3.0\text{ m})$.
* **Directed Hausdorff Distance**:
  $$d_H(\Gamma_{e_2}, \Gamma_{e_1}) = \sup_{p \in \Gamma_{e_2}} \inf_{q \in \Gamma_{e_1}} \|p - q\|_2$$
* **Road Widening Metric**: For overlapping matched segments $(e_1, e_2)$:
  $$\Delta W = \bar{W}(e_2) - \bar{W}(e_1)$$
  Classified as **ROAD_WIDENING** if $\Delta W \ge \max(2 \cdot \sigma_{\text{width}}, 1.5\text{ m})$ and $\bar{W}(e_2) \ge 6.096\text{ m}$.

---

## 4. Multi-Stage Architectural Modules

| Module ID | Module Name | Primary Responsibilities | Core Dependencies |
| :--- | :--- | :--- | :--- |
| **MOD-01** | `core.metadata` | GDAL/Rasterio raster metadata extraction, CRS resolution, affine parsing, tag classification | `rasterio`, `pyproj` |
| **MOD-02** | `core.gsd` | Exact metric GSD computation, ellipsoidal geodesics, feasibility classification | `pyproj`, `numpy` |
| **MOD-03** | `harmonization.footprint` | Bounding box, polygon footprint, intersection, disjoint detection, GeoJSON generation | `shapely`, `geopandas` |
| **MOD-04** | `harmonization.grid` | Common Analysis Grid (CAG), target CRS projection, alignment, anti-aliased resampling | `rasterio.warp`, `scipy` |
| **MOD-05** | `registration.engine` | Multi-resolution tie-point detection, LoFTR/SuperPoint/SIFT, RANSAC affine/homography | `opencv-python`, `torch` |
| **MOD-06** | `quality.masks` | Cloud/shadow/vegetation/water spectral indices (NDVI, NDWI, Fmask logic), SNR/blur metrics | `numpy`, `scikit-image` |
| **MOD-07** | `enhancement.models` | Optional symmetric enhancement (Restormer, SwinIR, Real-ESRGAN), noise profiling | `torch`, `torchvision` |
| **MOD-08** | `segmentation.engine` | Windowed inference, MiT-B4 SegFormer, DeepLabV3+, SAMGeo, overlap blending | `torch`, `timm`, `albumentations` |
| **MOD-09** | `geometry.width` | Medial axis skeletonization, Euclidean distance transform, perpendicular profiles | `scikit-image`, `scipy.ndimage` |
| **MOD-10** | `network.graph` | Topological planar graph construction, junction identification, edge attribution | `networkx`, `shapely` |
| **MOD-11** | `change.detector` | Road-aware spatial graph matching, buffer IoU, Hausdorff diffing, direct CD baselines | `shapely`, `geopandas`, `torch` |
| **MOD-12** | `export.gis` | Multi-layer GeoPackage (GPKG), Cloud Optimized GeoTIFFs, QGIS QGS project builder | `geopandas`, `fiona`, `rasterio` |
| **MOD-13** | `research.benchmarks` | Full ablation runner, resolution/registration stress tests, cross-sensor benchmarks | `pandas`, `matplotlib`, `scikit-learn` |
| **MOD-14** | `cli.interface` | Unified CLI commands (`inspect`, `align`, `extract`, `compare`, `benchmark`, `report`) | `typer`, `rich` |

---

## 5. Scalability, Memory & Tile Management Architecture

To process massive orbital scenes ($20{,}000 \times 20{,}000\text{ pixels}$, ~1.6 GB per 4-band image) on standard workstations and GPUs:
1. **Windowed Spatial Streaming**: GeoTIFFs are read lazily via `rasterio.windows.Window`.
2. **Overlapped Patch Inference**: Patches of $1024 \times 1024$ or $512 \times 512$ are ingested with a configurable stride overlap (e.g., $128\text{ px}$).
3. **2D Gaussian Spline Blending**: To prevent border seam artifacts, patch probabilities are weighted by a 2D circularly symmetric Gaussian window prior to accumulation into the target mosaic.
4. **Mixed Precision (AMP)**: FP16/BF16 autocast during inference to halve VRAM allocation and double throughput.
5. **Disk-Backed Memory Mapping**: Intermediate aligned rasters and distance transforms use memory-mapped arrays or temporary tiled GeoTIFFs when memory thresholds are exceeded.
