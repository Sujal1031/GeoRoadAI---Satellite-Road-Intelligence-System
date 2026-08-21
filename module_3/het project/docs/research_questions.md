# GeoRoadAI: Scientific Research Questions & Experimental Hypotheses

## 1. Primary Research Question

> **Primary Question**: *Can a geospatial AI pipeline reliably detect, delineate, and categorize physical civil roads $\ge 6.096\text{ m}$ ($20\text{ ft}$) in width that have appeared, disappeared, extended, or widened between two distinct satellite acquisitions without generating catastrophic false positives from radiometry, seasonal phenology, or registration errors?*

---

## 2. Secondary Research Questions & Formal Hypotheses

### RQ1: Spatial Resolution (GSD) Requirement
* **Question**: What is the upper limit of Ground Sample Distance (GSD) where a $6.096\text{ m}$ road can be reliably resolved, segmented, and width-estimated with $< 15\%$ width error?
* **Hypothesis ($H_1$)**: Based on the spatial Nyquist-Shannon sampling theorem and optical Point Spread Function (PSF) blurring, a road width must span at least 4 contiguous pixels across its cross-section for robust width estimation. Therefore, GSD must be $\le 1.5\text{ m}$ for detection and $\le 0.8\text{ m}$ for accurate morphological width categorization.
* **Metric Targets**: Centerline F1 $\ge 0.85$, Mean Absolute Error (MAE) of road width $\le 0.75\text{ m}$.

### RQ2: Co-Registration Error Sensitivity
* **Question**: How rapidly does change detection precision degrade as sub-pixel and multi-pixel misregistration errors ($0.0\text{ px}$ to $10.0\text{ px}$) are introduced between temporal acquisitions?
* **Hypothesis ($H_2$)**: Direct pixel-difference and naive change networks will exhibit quadratic decay in Precision as registration error exceeds $1.0\text{ px}$ due to boundary mismatch artifacts. In contrast, topology-aware centerline graph matching with a tolerance buffer ($r_{\text{tol}} \approx 1.5 \cdot \text{GSD}$) maintains stable F1 scores up to $3.0\text{ px}$ registration offset.
* **Metric Targets**: False Change Rate (FCR) $\le 5\%$ at $2\text{ px}$ misregistration for graph-based matching vs $> 35\%$ for direct pixel subtraction.

### RQ3: Impact of Symmetric Deep Image Enhancement
* **Question**: Does applying restorative pre-processing (denoising via Restormer, deblurring via SwinIR, or super-resolution via Real-ESRGAN) prior to segmentation improve downstream road change accuracy or introduce hallucinated artifacts?
* **Hypothesis ($H_3$)**: Denoising and edge-preserving deblurring provide modest gains ($+2\text{--}4\%$ IoU) on low-SNR or off-nadir acquisitions. However, generative super-resolution (ESRGAN) introduces hallucinated micro-textures and non-photogrammetric edge shifts, degrading metric width accuracy.
* **Constraint**: Enhancement must be applied symmetrically to $T_1$ and $T_2$ to prevent artificial change bias.

### RQ4: Multispectral (RGB + NIR) vs. 3-Band RGB Information
* **Question**: What quantitative advantage does Near-Infrared (NIR) band availability provide over standard RGB imagery in differentiating asphalt/gravel roads from spectral look-alikes (e.g., bare soil, dried grass, urban rooftops)?
* **Hypothesis ($H_4$)**: Inclusion of NIR and derived spectral indices (Normalized Difference Vegetation Index [NDVI], Normalized Difference Water Index [NDWI], Built-up Index [NDBI]) significantly reduces vegetation canopy confusion and seasonal grass false alarms, yielding a $> 8\%$ improvement in Road Recall in rural and agricultural biomes.

### RQ5: Digital Elevation Model (DEM) and Topographic Integration
* **Question**: Does the fusion of DEM-derived slope, aspect, and terrain roughness channels reduce false positive road detections along steep mountain ridges, drainage channels, and terrace walls?
* **Hypothesis ($H_5$)**: Roads are constrained by civil engineering gradient limits (typically $\le 12\text{--}15\%$ maximum grade). Conditioning segmentation or post-filtering on local slope masks out false positive ridge/cliff detections in rugged terrain.

### RQ6: Segmentation-First GIS Comparison vs. Direct End-to-End Change Detection
* **Question**: Does a two-stage paradigm (independent multi-temporal segmentation $\rightarrow$ morphological width extraction $\rightarrow$ topological graph comparison) outperform monolithic direct change detection architectures (e.g., ChangeFormer, BIT, Open-CD Changer)?
* **Hypothesis ($H_6$)**: Monolithic change models (ChangeFormer, BIT) are susceptible to superficial spectral differences (illumination, soil moisture, phenology) and cannot inherently verify physical width thresholds ($\ge 6.096\text{ m}$). The segmentation-first topological method yields superior semantic explainability, lower false alarm rates, and direct extraction of GIS-ready vector attributes.

### RQ7: Seasonal Phenology & Illumination Invariance
* **Question**: How do large temporal intervals with severe seasonal divergence (e.g., wet summer vs. snow/dormant winter, sun elevation delta $> 30^\circ$) affect road change classification?
* **Hypothesis ($H_7$)**: Unmasked seasonal variations cause substantial spectral drift. Road extraction models trained with heavy photometric and seasonal augmentations, combined with explicit occlusion masking, maintain $> 80\%$ of baseline performance across discordant seasons.

### RQ8: Explicit Cloud, Shadow, and Canopy Masking
* **Question**: How effectively does multi-layer occlusion disentanglement (separating clouds, cloud shadows, building/terrain shadows, and tree canopy) reduce false road removal classifications?
* **Hypothesis ($H_8$)**: Without occlusion masking, roads obscured by overhanging tree canopies or transient cloud shadows are erroneously classified as `REMOVED_ROAD`. Tagging these as `UNCERTAIN` or `OCCLUDED` prevents catastrophic false removal rates.

### RQ9: Heterogeneous Multi-GSD & Multi-Resolution Pairs
* **Question**: When $T_1$ and $T_2$ are acquired at disparate native resolutions (e.g., $T_1$ at $0.3\text{ m}$ WorldView-3 vs. $T_2$ at $1.5\text{ m}$ SPOT-7), what resampling and harmonization strategy minimizes synthetic change artifacts?
* **Hypothesis ($H_9$)**: Resampling both rasters to a Common Analysis Grid (CAG) at the coarser resolution ($\text{GSD}_{\text{target}} = 1.5\text{ m}$) using area-weighted anti-aliased averaging avoids edge ringing and pseudo-widening artifacts compared to naive bilinear upsampling of the coarser image.

### RQ10: Geographic & Biome Generalization
* **Question**: How well does a road segmentation and change detection model trained on North American/European urban and suburban landscapes generalize to arid deserts, dense tropical forests, and informal settlements?
* **Hypothesis ($H_10$)**: Unpaved roads and dirt tracks in arid/rural regions suffer high false negative rates unless fine-tuned with spatially and geographically stratified cross-biome datasets.

---

## 3. Summary of Research Evaluation Framework

| Research Question | Primary Variable | Control Variables | Primary Metric | Target Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **RQ1 (GSD)** | GSD ($0.3\text{m} \to 10\text{m}$) | Alignment, Sun angle | Width MAE, Centerline F1 | Resolvable at $\le 1.5\text{m}$ |
| **RQ2 (Registration)** | Shift ($0 \to 10\text{ px}$) | GSD, Radiometry | False Change Rate, F1 | Stable up to $3\text{ px}$ |
| **RQ3 (Enhancement)** | Denoise, Deblur, SR | Raw imagery | IoU, Width MAE | Denoise improves; SR distorts |
| **RQ4 (Multispectral)** | RGB vs. RGB+NIR | Same sensor | Recall in vegetated zones | $+8\%$ Recall with NIR |
| **RQ5 (DEM)** | Elevation slope layers | Spatial scene | False alarms in mountains | $-50\%$ false mountain roads |
| **RQ6 (Architecture)** | Seg+Graph vs. Direct CD | Identical inputs | Change F1, Explainability | Seg+Graph superior |
| **RQ7 (Seasonality)** | Summer vs Winter | Same location | False removal rate | $< 10\%$ seasonal false alarms |
| **RQ8 (Occlusion)** | Active masks vs None | Cloud/Tree scenes | Occlusion classification | Disentangles true changes |
| **RQ9 (Multi-GSD)** | $0.3\text{m} + 1.5\text{m}$ pair | Same ground truth | Pseudo-widening rate | Area-weighted CAG is optimal |
| **RQ10 (Geography)** | Urban, Rural, Arid | Stratified splits | Cross-region IoU | Geographic invariance |
