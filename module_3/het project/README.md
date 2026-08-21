# GeoRoadAI: Multi-Temporal Satellite Road Change Detection & Physical Width Estimation

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Target](https://img.shields.io/badge/Target_Road-≥_6.096m_(20ft)-green.svg)]()
[![Build](https://img.shields.io/badge/Tests-10%2F10_Passing-brightgreen.svg)]()

**GeoRoadAI** is a research-grade and production-oriented geospatial artificial intelligence framework designed to detect, measure, and validate changes in civil roads that are at least **20 feet (6.096 meters)** wide using multi-temporal, georeferenced satellite imagery.

---

## 1. Quick Installation

### Standard Linux / macOS / Windows
```bash
# 1. Clone repository
git clone https://github.com/georoadai/georoadai.git
cd georoadai

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install local package in editable mode
pip install -e .
```

---

## 2. Fast Demonstration Mode (Deadline / Validation)

GeoRoadAI includes a zero-download synthetic demo generator that creates georeferenced before/after GeoTIFF pairs with known ground-truth roads, widened sections, new branches, and simulated cloud/shadow occlusions:

```bash
# Run one-command automated demo
python -m georoad_ai.cli demo --output ./results_demo
```

### Windows PowerShell:
```powershell
python -m georoad_ai.cli demo --output .\results_demo
```

---

## 3. Real Data Execution (CLI Commands)

### A. End-to-End Analysis
```bash
python -m georoad_ai.cli analyze \
    --before /path/to/BEFORE.tif \
    --after /path/to/AFTER.tif \
    --output ./results \
    --threshold 6.096
```

### B. Inspect Metadata, GSD & Resolvability
```bash
python -m georoad_ai.cli info --image /path/to/satellite.tif
```

### C. Quality & Occlusion Audit (Cloud %, Shadow %, Blur)
```bash
python -m georoad_ai.cli quality --image /path/to/satellite.tif --output ./results/quality
```

### D. Road Segmentation & Probability Extraction
```bash
python -m georoad_ai.cli segment --image /path/to/satellite.tif --output ./results/segmentation
```

### E. Compare Road Networks
```bash
python -m georoad_ai.cli compare \
    --before /path/to/BEFORE.tif \
    --after /path/to/AFTER.tif \
    --output ./results
```

---

## 4. Output Artifacts Directory Structure

```
results/
├── metadata/
│   ├── before.json                 # T1 metadata & provenance classification
│   ├── after.json                  # T2 metadata & provenance classification
│   └── compatibility.json          # Bitemporal compatibility risk score
├── quality/
│   ├── before.json                 # T1 blur score, SNR, cloud/shadow %
│   ├── after.json                  # T2 blur score, SNR, cloud/shadow %
│   ├── cloud_before.tif            # T1 cloud probability raster
│   ├── cloud_after.tif             # T2 cloud probability raster
│   ├── shadow_before.tif           # T1 shadow mask
│   └── shadow_after.tif            # T2 shadow mask
├── alignment/
│   ├── aligned_before.tif          # Reprojected & harmonized T1 GeoTIFF
│   ├── aligned_after.tif           # Photogrammetrically co-registered T2 GeoTIFF
│   └── registration.json           # Tie-point RMSE & invariant patch NCC
├── segmentation/
│   ├── before_probability.tif      # T1 continuous road probability [0, 1]
│   ├── after_probability.tif       # T2 continuous road probability [0, 1]
│   ├── before_mask.tif             # T1 clean binary road surface mask
│   └── after_mask.tif              # T2 clean binary road surface mask
├── roads/
│   ├── before_roads.gpkg           # T1 vector road centerlines with physical widths
│   ├── after_roads.gpkg            # T2 vector road centerlines with physical widths
│   ├── before_centerlines.geojson  # T1 GeoJSON format
│   └── after_centerlines.geojson   # T2 GeoJSON format
├── change/
│   ├── change_mask.tif             # 8-bit classified raster change map
│   └── road_changes.gpkg           # OGC GeoPackage vector changes (NEW, REMOVED, WIDENED)
├── statistics/
│   └── summary.json                # Summary change lengths (km) and counts
└── report/
    └── report.html                 # Interactive, executive standalone HTML report
```

---

## 5. QGIS Inspection Workflow

All exported vectors and rasters can be dragged directly into **QGIS** for GIS visualization and analysis:
1. Drag `results/alignment/aligned_before.tif` and `aligned_after.tif` as base imagery.
2. Drag `results/change/road_changes.gpkg` (style by `change_type`: `NEW_ROAD` in Green, `ROAD_WIDENING` in Blue, `REMOVED_ROAD` in Red).
3. Drag `results/roads/after_roads.gpkg` (label by `mean_width_m` to inspect physical road widths).

---

## 6. Mandatory Scientific Limitations & Engineering Disclosures

1. **GSD Resolvability Constraint**: A 20-ft ($6.096\text{ m}$) civil road cannot be reliably resolved when $\text{GSD} > 1.5\text{ m}$. Physical width estimates carry higher boundary variance in lower-resolution imagery ($> 3.0\text{ m}$ GSD).
2. **Super-Resolution Does Not Recover Missing Sensor Data**: Generative image super-resolution creates plausible edge sharpening but does not recover unobserved physical ground truth.
3. **Occlusion vs. Removal Safety Rules**: Tree canopies, seasonal foliage, and cloud shadows are explicitly classified as `OCCLUDED` / `UNCERTAIN` rather than falsely asserting that infrastructure was removed.
4. **Co-Registration Dependency**: Change detection precision depends on sub-pixel alignment. When tie-point RMSE exceeds $1.5\text{ pixels}$, changes are flagged as `UNCERTAIN` to prevent false boundary shearing alarms.
5. **Validation Scope**: Synthetic demonstration results verify software architecture and workflow correctness, but do not substitute for empirical surveyor ground-truth validation.
