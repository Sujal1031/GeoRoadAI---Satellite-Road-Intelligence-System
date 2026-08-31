# GeoRoadAI Data Architecture & Research Dataset Guide

## 1. No External Dataset Download Required for Fast Prototype

GeoRoadAI is designed to run **locally and immediately** on your own satellite GeoTIFF files or via the built-in synthetic demonstration mode:

```bash
# Run immediate end-to-end demo without any downloads
python -m georoad_ai.cli demo --output ./results_demo
```

---

## 2. Research Extensibility & Dataset Adapters

Although the fast prototype does not require downloading massive datasets, GeoRoadAI provides standard adapters for fine-tuning and benchmarking on public satellite datasets:

### 2.1 Road Extraction Datasets (Segmentation Pre-training)
- **SpaceNet 3 & 5 (Maxar VHR $0.3\text{m}\text{--}0.5\text{m}$)**:
  - *Format*: Pan-sharpened 8-band / RGB GeoTIFFs + GeoJSON road network speed vectors.
  - *Adapter Target*: `georoadai.data.adapters.spacenet`
- **DeepGlobe Road Extraction ($0.5\text{m}$ DigitalGlobe RGB)**:
  - *Format*: $1024 \times 1024$ image tiles + binary road mask PNGs.
  - *Adapter Target*: `georoadai.data.adapters.deepglobe`
- **Massachusetts Roads ($1.0\text{m}$ Aerial Orthos)**:
  - *Format*: $1500 \times 1500$ aerial tiles + raster road masks.
  - *Adapter Target*: `georoadai.data.adapters.massachusetts`

### 2.2 Multi-Temporal Change Detection Datasets (Bitemporal Benchmarking)
- **S2Looking ($0.5\text{m}\text{--}0.8\text{m}$ Side-Looking Satellite)**:
  - *Format*: Multi-temporal pairs with rural infrastructure and road changes.
  - *Adapter Target*: `georoadai.data.adapters.s2looking`
- **LEVIR-CD / LEVIR-CD+ ($0.5\text{m}$ Google Earth VHR)**:
  - *Format*: Building changes (Useful as a negative control; do not use as proof of road change performance).

---

## 3. Standard Custom Data Ingestion Format

To analyze your own satellite imagery, simply place two georeferenced GeoTIFF files:

```bash
python -m georoad_ai.cli analyze \
    --before /path/to/2023_WorldView3.tif \
    --after /path/to/2025_WorldView3.tif \
    --output ./my_analysis_results
```
