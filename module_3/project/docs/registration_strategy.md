# GeoRoadAI: Photogrammetric Co-Registration Strategy & Quality Assurance

## 1. The Critical Role of Co-Registration in Temporal Change Detection

In multi-temporal satellite imagery, sub-pixel misregistration introduces artificial edge gradients at every road boundary, building edge, and field margin. For a $6.096\text{ m}$ road imaged at $0.5\text{ m}$ GSD (spanning ~12 pixels), a misregistration of merely $2\text{ pixels}$ ($1.0\text{ m}$) causes:
- A $16.7\%$ false erosion on one road shoulder.
- A $16.7\%$ false dilation (widening) on the opposing shoulder.
- Severe false positive change alarms in direct pixel-level subtraction.

```
Ground Reality: UNCHANGED ROAD (Width = 12 px)
T1 Aligned:      [████████████]
T2 Shifted (+2):     [████████████]
Naïve Diff:      [██]        [██]  <-- 4 False Change Pixels (33% of road area!)
```

Therefore, GeoRoadAI mandates a rigorous, multi-tiered photogrammetric co-registration pipeline before any temporal inference or comparison.

---

## 2. Multi-Stage Registration Architecture

```mermaid
flowchart TD
    subgraph Stage1 ["Stage 1: Georeferenced Coarse Harmonization"]
        P1["Reproject T1 and T2 to Common Projected CRS (e.g., UTM)"]
        P2["Crop to Geographic Intersection Footprint"]
        P3["Resample to Common Pixel Analysis Grid (CAG)"]
    end

    subgraph Stage2 ["Stage 2: Frequency-Domain Global Translation"]
        PC1["Band Selection (Panchromatic / Green band)"]
        PC2["Log-Polar Fourier Phase Correlation"]
        PC3["Coarse Global Shift Vector (dx_0, dy_0, dθ_0)"]
    end

    subgraph Stage3 ["Stage 3: Deep & Invariant Tie-Point Extraction"]
        TP1["Invariant Feature Detection: LoFTR / SuperPoint / SIFT"]
        TP2["Stable Feature Masking: Exclude Water, Clouds, Dense Vegetation"]
        TP3["High-Confidence Dual-Softmax / LightGlue Feature Matching"]
    end

    subgraph Stage4 ["Stage 4: Geometric Transformation & Robust Estimation"]
        R1["MAGSAC++ / RANSAC Outlier Rejection"]
        R2["Transform Estimation: Affine / Homography / Thin-Plate Spline (TPS)"]
        R3["Sub-Pixel Bilinear / Lanczos Resampling of T2 -> T1"]
    end

    subgraph Stage5 ["Stage 5: Quality Gate & Validation Engine"]
        QG1["Tie-Point Residual RMSE Calculation (Pixels & Meters)"]
        QG2["Patch-Based Normalized Cross-Correlation (NCC) on Invariant Land"]
        QG3["Decision: PASS / LOW_CONFIDENCE / REGISTRATION_FAILED"]
    end

    Stage1 --> Stage2 --> Stage3 --> Stage4 --> Stage5
```

---

## 3. Detailed Algorithmic Components

### 3.1 Frequency-Domain Phase Correlation (Coarse Pre-Alignment)
For images $f_1(x,y)$ and $f_2(x,y)$ related by translation $(\Delta x, \Delta y)$:
$$F_2(u,v) = F_1(u,v) e^{-j 2\pi (u \Delta x / M + v \Delta y / N)}$$
The normalized cross-power spectrum is:
$$R(u,v) = \frac{F_1(u,v) F_2^*(u,v)}{|F_1(u,v) F_2^*(u,v)|} = e^{j 2\pi (u \Delta x / M + v \Delta y / N)}$$
The inverse Fourier transform $\mathcal{F}^{-1}\{R\}$ yields an idealized Dirac delta $\delta(x + \Delta x, y + \Delta y)$, determining translation to sub-pixel accuracy via parabolic interpolation around the peak.

### 3.2 Deep Invariant Tie-Point Extraction (LoFTR / SuperPoint + LightGlue)
1. **LoFTR (Local Feature TRansformer)**: Operates detector-free using self- and cross-attention transformers over dense feature grids, maintaining robust correspondence in low-texture, seasonal, or agricultural terrain where SIFT/ORB corner detectors fail.
2. **Stable Landmark Masking**: Tie-point extraction is restricted to invariant spatial zones using pre-computed masks:
   $$\mathcal{M}_{\text{stable}} = \neg \mathcal{M}_{\text{cloud}} \land \neg \mathcal{M}_{\text{water}} \land \neg (\text{NDVI} > 0.65) \land \neg \mathcal{M}_{\text{deep\_shadow}}$$

### 3.3 Robust Geometric Transformation Estimation
Given $N$ matched tie-point pairs $\{(p_i, q_i)\}_{i=1}^N$:
1. **Affine Transformation** (6 Degrees of Freedom, for standard flat or orthorectified imagery):
   $$\begin{bmatrix} x' \\ y' \end{bmatrix} = \begin{bmatrix} a_{11} & a_{12} \\ a_{21} & a_{22} \end{bmatrix} \begin{bmatrix} x \\ y \end{bmatrix} + \begin{bmatrix} t_x \\ t_y \end{bmatrix}$$
2. **MAGSAC++ Optimization**: Solves for transformation parameters while minimizing the geometric transfer error $\sum_i \rho(\|q_i - T(p_i)\|_2)$ with marginalizing noise scale.
3. **Thin-Plate Spline (TPS) Warping**: Deployed when local topographic parallax remains after orthorectification, utilizing smooth radial basis functions $U(r) = r^2 \ln r$.

---

## 4. Registration Quality Gate & Assurance Metrics

The registration engine computes three rigorous metrics before permitting downstream analysis:

### 4.1 Tie-Point Root Mean Square Error (RMSE)
$$\text{RMSE}_{\text{px}} = \sqrt{\frac{1}{K} \sum_{k=1}^K \|q_k - \hat{T}(p_k)\|_2^2}, \quad \text{RMSE}_{\text{m}} = \text{RMSE}_{\text{px}} \cdot \text{GSD}$$

### 4.2 Patch Normalized Cross-Correlation (NCC)
Over $M$ uniformly distributed $64 \times 64$ stable invariant ground patches:
$$\text{NCC}(I_1, I_2) = \frac{1}{M} \sum_{m=1}^M \frac{\sum (I_{1,m} - \bar{I}_{1,m})(I_{2,m} - \bar{I}_{2,m})}{\sqrt{\sum (I_{1,m} - \bar{I}_{1,m})^2 \sum (I_{2,m} - \bar{I}_{2,m})^2}}$$

### 4.3 Classification & Quality Thresholds

| Classification Status | $\text{RMSE}_{\text{px}}$ Threshold | Mean Invariant Patch NCC | Action Taken |
| :--- | :--- | :--- | :--- |
| **`REGISTRATION_SUCCESS`** | $\text{RMSE}_{\text{px}} \le 0.75\text{ px}$ | $\text{NCC} \ge 0.82$ | Unconditional downstream pipeline execution |
| **`REGISTRATION_LOW_CONFIDENCE`** | $0.75\text{ px} < \text{RMSE}_{\text{px}} \le 1.50\text{ px}$ | $0.65 \le \text{NCC} < 0.82$ | Pipeline proceeds; all changes flagged `UNCERTAIN` |
| **`REGISTRATION_FAILED`** | $\text{RMSE}_{\text{px}} > 1.50\text{ px}$ or $< 15\text{ inliers}$ | $\text{NCC} < 0.65$ | **Pipeline Aborts with explicit error report** |

---

## 5. Failure Handling & Diagnostic Audit Logging

Under no circumstances does GeoRoadAI proceed silently with corrupted registration. If `REGISTRATION_FAILED` occurs:
1. `registration_report.json` is generated containing:
   - Initial shift estimates and tie-point count.
   - Spatial distribution of failed tie points.
   - Visual vector error field overlay (`registration_residual_vectors.geojson`).
2. An informative `PhotogrammetricRegistrationError` is raised with root cause classification (`LOW_INLIER_DENSITY`, `SEVERE_NON_RIGID_DISTORTION`, `EXTREME_OCCLUSION_CONTAMINATION`).
