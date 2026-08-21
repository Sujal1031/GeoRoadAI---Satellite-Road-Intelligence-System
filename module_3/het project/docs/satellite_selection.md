# GeoRoadAI: Satellite & Sensor Feasibility Analysis

## 1. Physical Resolvability of a 6.096 m (20 ft) Civil Road

To detect and delineate a physical road with width $W_{\text{target}} = 6.096\text{ m}$, we analyze the interaction between the sensor's **Ground Sample Distance (GSD)**, **Optical Modulation Transfer Function (MTF)**, **Signal-to-Noise Ratio (SNR)**, and **Pixel Ground Footprint**.

### 1.1 Nyquist-Shannon Sampling & Modulation Transfer Function (MTF)
By the spatial Nyquist-Shannon criterion, sampling a spatial frequency $f_s$ requires at least 2 samples per period. A road cross-section can be modeled as a top-hat pulse of width $W$. In the spatial frequency domain, the optical system acts as a low-pass filter defined by the Point Spread Function $\text{PSF}(x,y)$:
$$I_{\text{sensor}}(x,y) = (I_{\text{ground}} * \text{PSF})(x,y) + \eta(x,y)$$

```
Ground Road Profile         Sensor PSF Convolution         Discrete Pixels Sampled
      ┌────────┐                  ┌──────────┐                  ┌──┐┌──┐┌──┐┌──┐
──────┘        └──────  *   ──────┘          └──────  =   ──────┘  └┘  └┘  └┘  └──────
  Width = 6.096 m               Optical Blur                N_pixels = W / GSD
```

1. **Sub-Pixel Regime ($N_{\text{pixels}} < 1.0$, GSD $> 6.1\text{m}$)**:
   - The entire road width is contained within a single mixed pixel.
   - Spectral unmixing can estimate road presence, but **physical width and precise edge delineation are mathematically indeterminate**.
2. **Marginal Regime ($1.0 \le N_{\text{pixels}} < 2.5$, $2.5\text{m} < \text{GSD} \le 6.1\text{m}$)**:
   - A single pure road pixel may exist flanked by mixed boundary pixels.
   - High susceptibility to aliasing; edge uncertainty exceeds $\pm 50\%$.
3. **Sufficient Resolvability ($2.5 \le N_{\text{pixels}} < 6.0$, $1.0\text{m} < \text{GSD} \le 2.5\text{m}$)**:
   - Road centerline is well-defined; boundary gradient is detectable.
   - Width estimation accuracy within $\pm 15\text{--}25\%$.
4. **Photogrammetric Delineation ($N_{\text{pixels}} \ge 6.0$, GSD $\le 1.0\text{m}$)**:
   - Crisp interior plateau; distinct left and right shoulder transitions.
   - Width estimation accuracy $< 5\text{--}10\%$.

---

## 2. Satellite & Aerial Sensor Comprehensive Matrix

| Satellite / Sensor | Native Pan GSD | Native MS GSD | Spectral Bands | Radiometric Depth | Revisit Rate | Road Resolvability (6.096 m) | Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **WorldView-3 / 4** (Maxar) | $0.31\text{ m}$ | $1.24\text{ m}$ (8-band) | Pan, Coastal, RGB, RedEdge, NIR1, NIR2, SWIR | 11/14-bit | $< 1\text{ day}$ | **$19.7\text{ px}$ (EXCELLENT)** | **Tier 1 (Gold Standard)** |
| **Pléiades Neo** (Airbus) | $0.30\text{ m}$ | $1.20\text{ m}$ (6-band) | Pan, DeepBlue, RGB, RedEdge, NIR | 12-bit | Daily | **$20.3\text{ px}$ (EXCELLENT)** | **Tier 1 (Gold Standard)** |
| **WorldView-2** (Maxar) | $0.46\text{ m}$ | $1.84\text{ m}$ | Pan, Coastal, RGB, RedEdge, NIR1, NIR2 | 11-bit | $1.1\text{ days}$ | **$13.3\text{ px}$ (VERY GOOD)** | **Tier 1 (Primary)** |
| **Pléiades 1A / 1B** (Airbus) | $0.50\text{ m}$ | $2.00\text{ m}$ | Pan, RGB, NIR | 12-bit | Daily | **$12.2\text{ px}$ (VERY GOOD)** | **Tier 1 (Primary)** |
| **PlanetScope SuperDove (PSB.SD)** | N/A | $3.0\text{ m}$ | 8 bands (Coastal, RGB, 3 RedEdge, NIR) | 12-bit | Daily (Constellation) | **$2.03\text{ px}$ (DIFFICULT)** | **Tier 2 (Cadence Monitor)** |
| **SPOT-6 / 7** (Airbus) | $1.50\text{ m}$ | $6.00\text{ m}$ | Pan, RGB, NIR | 12-bit | Daily | **$4.06\text{ px}$ (POTENTIALLY DETECTABLE)** | **Tier 2 (Regional Survey)** |
| **NAIP Aerial Ortho** (USDA) | N/A | $0.60\text{ m}$ | RGB, NIR | 8/16-bit | 2–3 years | **$10.2\text{ px}$ (VERY GOOD)** | **Tier 1 (Validation)** |
| **Sentinel-2A / 2B** (ESA) | N/A | $10.0\text{ m}$ (RGB/NIR) | 13 bands (Visible to SWIR) | 12-bit | 5 days | **$0.61\text{ px}$ (VERY POOR)** | **Unusable for 6m roads** |
| **Landsat-8 / 9 (OLI/TIRS)** (USGS) | $15.0\text{ m}$ (Pan) | $30.0\text{ m}$ | 11 bands | 12/14-bit | 16 days | **$0.20\text{ px}$ (VERY POOR)** | **Unusable for 6m roads** |

---

## 3. Detailed Sensor Engineering Assessments

### 3.1 Tier 1: Very High Resolution (VHR) Sensors ($\text{GSD} \le 0.8\text{ m}$)
- **Applicability**: Unconditional road extraction, sub-meter boundary localization, precise physical width measurement, and temporal change tracking.
- **Pansharpening Strategy**: Apply Gram-Schmidt or Component Substitution (CS) pansharpening to fuse $0.3\text{m}$ panchromatic with $1.2\text{m}$ multispectral bands, preserving sharp road edges while retaining multispectral NIR signature for vegetation masking.

### 3.2 Tier 2: High Resolution (HR) Constellations ($1.0\text{ m} \le \text{GSD} \le 3.0\text{ m}$)
- **PlanetScope SuperDove ($3.0\text{ m}$)**:
  - *Feasibility*: 6.096 m road = 2.03 pixels.
  - *Capability*: Can detect new highway corridors and major arterial extensions; cannot reliably discern widening of 1–2 meters.
  - *Role in GeoRoadAI*: Rapid temporal cadence alerting (daily screening) triggering tasking of VHR acquisitions.

### 3.3 Negative Control: Medium Resolution (MR) Sensors ($\text{GSD} \ge 10.0\text{ m}$)
- **Sentinel-2 & Landsat-8/9**:
  - A 6.096 m road occupies $< 0.37$ of a Sentinel-2 pixel area ($100\text{ m}^2$).
  - Spectral unmixing can detect massive multi-lane highway clearings (width $> 30\text{ m}$), but cannot resolve standard 2-lane 6.096 m roads.
  - The system rejects Sentinel-2/Landsat as `UNRESOLVABLE_TARGET` at the metadata feasibility stage.

---

## 4. Off-Nadir Viewing Geometry & Solar Angle Bounds

To maintain photogrammetric co-registration accuracy and prevent severe building/terrain lean occlusion:
* **Off-Nadir Viewing Angle**: Enforce $\theta_{\text{view}} \le 25.0^\circ$ (Reject $> 35.0^\circ$).
* **Viewing Angle Delta ($|\theta_1 - \theta_2|$)**: Flag `HIGH_RISK_PARALLAX` if $> 15.0^\circ$.
* **Sun Elevation**: Enforce $\alpha_{\text{sun}} \ge 25.0^\circ$ (low solar elevations cast elongated shadows obscuring road corridors).
* **Sun Azimuth Delta ($|\phi_1 - \phi_2|$)**: Divergence $> 90^\circ$ produces opposing building shadows requiring explicit shadow compensation.
