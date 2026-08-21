# GeoRoadAI: Empirical Experiment Matrix & Stress-Testing Protocols

## 1. Primary Methodological Comparison Matrix

GeoRoadAI benchmarks 6 distinct methodological paradigms on the standardized `GeoRoad-CD` benchmark suite:

```mermaid
graph TD
    subgraph Methods ["Benchmark Methodologies"]
        MA["Method A: Raw Segmentation + GIS Topological Comparison"]
        MB["Method B: Enhanced (Restormer) Segmentation + GIS Comparison"]
        MC["Method C: ChangeFormer (Siamese Transformer Direct CD)"]
        MD["Method D: BIT (Bitemporal Image Transformer Direct CD)"]
        ME["Method E: Open-CD Changer (Feature Interaction Direct CD)"]
        MF["Method F: Hybrid (Segmentation-Gated Direct CD)"]
    end
```

| Method ID | Pipeline Paradigm | Preprocessing / Enhancement | Temporal Core Engine | Post-Processing & Verification | Output Artifacts |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **METHOD A** | Two-Stage Semantic | None (Raw Radiometry) | SegFormer MiT-B4 ($T_1, T_2$) | Medial Axis Width + Topological Graph Match | Attributed Vector GPKG + Rasters |
| **METHOD B** | Two-Stage Semantic | Restormer Denoising / Deblurring | SegFormer MiT-B4 ($T_1, T_2$) | Medial Axis Width + Topological Graph Match | Attributed Vector GPKG + Rasters |
| **METHOD C** | Direct Bitemporal CD | None (Raw Radiometry) | ChangeFormer (MiT-B3 Siamese) | Thresholding + Morphological Clean | Change Probability & Binary Raster |
| **METHOD D** | Direct Bitemporal CD | None (Raw Radiometry) | BIT (ResNet-18 + Spatial Tokens) | Thresholding + Morphological Clean | Change Probability & Binary Raster |
| **METHOD E** | Direct Bitemporal CD | None (Raw Radiometry) | Open-CD Changer | Flow Dual-Alignment Head | Change Probability & Binary Raster |
| **METHOD F** | Hybrid Multi-Stage | Restormer Denoising | SegFormer + ChangeFormer Fusion | Topology Verification + Width Gating | Multi-Layer Vector GPKG + Heatmaps |

---

## 2. Comprehensive Ablation Study Matrix

| Experiment ID | Pipeline Variable | Variant Tested | Control Configuration | Scientific Hypothesis Tested |
| :--- | :--- | :--- | :--- | :--- |
| **ABL-01** | Cloud Masking | `None` vs. `Multispectral Fmask` | Method A, cloudy scenes | Occlusion masking eliminates false road removals |
| **ABL-02** | Shadow Masking | `None` vs. `Radiometric Shadow Mask` | Method A, urban canyons | Shadow disentanglement reduces false road width deltas |
| **ABL-03** | Spectral Bands | `RGB (3-Band)` vs. `RGB + NIR (4-Band)` | Method A, agricultural/rural scenes | NIR improves asphalt/vegetation contrast |
| **ABL-04** | Image Enhancement | `Raw` vs. `Restormer` vs. `SwinIR` vs. `Real-ESRGAN` | Method A, low-light & noisy sensors | Denoising helps; Super-Resolution distorts width |
| **ABL-05** | DEM Topography | `No DEM` vs. `DEM Slope Constraint` | Method A, mountainous terrain | Slope thresholding ($< 15\%$) eliminates ridge artifacts |
| **ABL-06** | Photogrammetric Co-Reg | `Disabled (Raw Georef)` vs. `Enabled (LoFTR/RANSAC)` | Method A, all scenes | Co-registration prevents boundary shear artifacts |

---

## 3. Stress-Testing Protocols & Parameter Sweeps

### 3.1 Registration Error Stress Test
* **Objective**: Evaluate sensitivity to sub-pixel and multi-pixel misregistration.
* **Perturbation Protocol**: Artificially introduce pure translation and rotational offsets into $T_2$ relative to $T_1$:
  $$\Delta \mathbf{r} \in \{0.0\text{ px}, 1.0\text{ px}, 2.0\text{ px}, 3.0\text{ px}, 5.0\text{ px}, 10.0\text{ px}\}, \quad \Delta \theta \in \{0.0^\circ, 0.5^\circ, 1.0^\circ\}$$
* **Monitored Metrics**: Precision, Recall, Change F1, False Change Rate (FCR % of unchanged road area falsely flagged as changed).

```
Expected Sensitivity Curve:
FCR (%)
 50 |                                       ... Direct CD (ChangeFormer)
 40 |                                  ..''
 30 |                             ..''
 20 |                       ...''
 10 |                 ..'''                 ____ GeoRoadAI Graph Matching
  0 +────────────''''───────────────────────
    0 px        1 px        2 px        3 px        5 px        10 px (Shift)
```

### 3.2 Spatial Resolution (GSD) Stress Test
* **Objective**: Determine the empirical lower limit of spatial resolution for resolving $6.096\text{ m}$ roads.
* **Degradation Protocol**: Downsample native $0.3\text{ m}$ imagery using area-weighted anti-aliased integration to synthetic GSDs:
  $$\text{GSD} \in \{0.3\text{ m}, 0.5\text{ m}, 1.0\text{ m}, 2.0\text{ m}, 3.0\text{ m}, 5.0\text{ m}, 10.0\text{ m}\}$$
* **Monitored Metrics**: Pixels across road ($N = 6.096 / \text{GSD}$), Road Recall, Centerline Completeness, Width MAE ($\text{m}$), Change Detection F1.

### 3.3 Temporal Interval & Phenology Stress Test
* **Objective**: Quantify false positive degradation across widening temporal baselines and seasonal shifts.
* **Pairs Evaluated**:
  1. *Same-Month Intra-Year* ($\Delta t \le 30\text{ days}$, similar sun elevation)
  2. *Cross-Season Intra-Year* ($\Delta t \approx 6\text{ months}$, Peak Summer vs. Dormant Winter)
  3. *Inter-Year 1-Year Baseline* ($\Delta t = 1\text{ year}$, matched season)
  4. *Long-Term Multi-Year Baseline* ($\Delta t \ge 5\text{ years}$, sensor aging & urban evolution)

### 3.4 Cross-Sensor & Cross-Platform Transfer Matrix
* **Objective**: Measure domain-shift degradation when $T_1$ and $T_2$ originate from heterogeneous satellites.
* **Evaluation Pairs**:
  - *Homogeneous Gold Standard*: WorldView-3 ($0.3\text{m}$) $\to$ WorldView-3 ($0.3\text{m}$)
  - *Cross-VHR Inter-Vendor*: WorldView-3 ($0.3\text{m}$) $\to$ Pléiades Neo ($0.3\text{m}$)
  - *VHR to HR Multi-Resolution*: WorldView-2 ($0.5\text{m}$) $\to$ SPOT-7 ($1.5\text{m}$)
  - *Commercial to Public Sensor*: WorldView-3 ($0.3\text{m}$) $\to$ NAIP Aerial ($0.6\text{m}$)

---

## 4. Evaluation Metrics & Statistical Formulation

1. **Pixel-Level Semantic Metrics**:
   $$\text{IoU} = \frac{|P \cap Y|}{|P \cup Y|}, \quad \text{Dice / F1} = \frac{2 |P \cap Y|}{|P| + |Y|}$$
2. **Topological Network Metrics (SpaceNet Metric)**:
   - **Completeness (Recall)**: Length of ground truth centerline within buffer $r_{\text{tol}}$ of extracted centerline divided by total ground truth length.
   - **Correctness (Precision)**: Length of extracted centerline within buffer $r_{\text{tol}}$ of ground truth divided by total extracted length.
   - **APLS (Almost Pairwise Shortest Paths)**: Topological routing metric penalizing disconnected network components.
3. **Physical Width Error**:
   $$\text{MAE}_{\text{width}} = \frac{1}{N} \sum_{i=1}^N |\hat{W}_i - W_{\text{true}, i}|, \quad \text{RMSE}_{\text{width}} = \sqrt{\frac{1}{N} \sum_{i=1}^N (\hat{W}_i - W_{\text{true}, i})^2}$$
4. **Computational Efficiency**:
   - Runtime per $1\text{ km}^2$ ($T_{\text{sec}}$)
   - Peak GPU VRAM (GB)
   - Model Flops and Parameter Count (M)
