# GeoRoadAI: Data Architecture, Dataset Specification & Governance

## 1. Road-Specific Multi-Temporal Dataset Specification

To rigorously evaluate and benchmark temporal road changes without data leakage, GeoRoadAI formalizes a standardized multi-temporal geospatial dataset schema: **GeoRoad-CD**.

### 1.1 Directory Structure & File Hierarchy

```
datasets/GeoRoad-CD/
├── metadata.json                     # Dataset-wide specification, version, CRS definitions
├── train/
│   ├── scene_001/
│   │   ├── scene_metadata.json       # Sensor, sun/view geometry, acquisition dates, GSD
│   │   ├── before_image.tif          # Calibrated T1 orthorectified GeoTIFF (RGB + NIR)
│   │   ├── after_image.tif           # Calibrated T2 orthorectified GeoTIFF (RGB + NIR)
│   │   ├── before_road_mask.tif      # Binary road surface mask at T1 (uint8: 0, 1, 255=NoData)
│   │   ├── after_road_mask.tif       # Binary road surface mask at T2 (uint8: 0, 1, 255=NoData)
│   │   ├── change_mask.tif           # Pixel-level change category (uint8)
│   │   ├── cloud_mask_t1.tif         # Fmask/cloud probability T1
│   │   ├── cloud_mask_t2.tif         # Fmask/cloud probability T2
│   │   ├── shadow_mask_t1.tif        # Shadow mask (cloud/building/tree) T1
│   │   ├── shadow_mask_t2.tif        # Shadow mask (cloud/building/tree) T2
│   │   ├── dem.tif                   # Co-registered Digital Elevation Model (float32 meters)
│   │   ├── before_roads.geojson      # Vector centerline graph with physical width & class at T1
│   │   ├── after_roads.geojson       # Vector centerline graph with physical width & class at T2
│   │   └── road_changes.geojson      # Vector change features with change_type, width deltas
├── val/
│   └── ... (geographically disjoint scenes)
└── test/
    └── ... (independent geographic and biomic regions)
```

---

## 2. GeoJSON Vector Annotation Schema

### 2.1 Road Centerline Feature (`before_roads.geojson` / `after_roads.geojson`)
Each road segment is stored as a `LineString` or `MultiLineString` with the following attributes:

```json
{
  "type": "Feature",
  "geometry": {
    "type": "LineString",
    "coordinates": [[-122.41941, 37.77492], [-122.41850, 37.77510]]
  },
  "properties": {
    "road_id": "ROAD_T1_004921",
    "date": "2023-04-15T10:32:00Z",
    "road_class": "PRIMARY_HIGHWAY",
    "surface_type": "ASPHALT",
    "min_width_m": 7.15,
    "mean_width_m": 7.42,
    "median_width_m": 7.40,
    "max_width_m": 7.80,
    "is_target_road": true,
    "length_m": 124.8,
    "confidence": 0.96,
    "visibility": "CLEAR",
    "occlusion_ratio": 0.02,
    "gsd_m": 0.50
  }
}
```

### 2.2 Road Change Feature (`road_changes.geojson`)
Every temporal transition is codified with provenance:

```json
{
  "type": "Feature",
  "geometry": {
    "type": "LineString",
    "coordinates": [[-122.41850, 37.77510], [-122.41720, 37.77535]]
  },
  "properties": {
    "change_id": "CHG_2023_2025_0012",
    "change_type": "NEW_ROAD",
    "before_status": "NON_EXISTENT",
    "after_status": "CONFIRMED",
    "before_width_m": 0.0,
    "after_width_m": 8.25,
    "width_delta_m": 8.25,
    "length_m": 142.1,
    "confidence": 0.94,
    "acceptance_status": "CONFIRMED",
    "registration_rmse_px": 0.42,
    "image_quality_t1": "EXCELLENT",
    "image_quality_t2": "GOOD",
    "occlusion_context": "CLEAR",
    "before_date": "2023-04-15",
    "after_date": "2025-05-20"
  }
}
```

---

## 3. Pixel-Level Change Encoding

`change_mask.tif` uses a standardized 8-bit unsigned integer taxonomy:

| Value | Category Label | Description |
| :---: | :--- | :--- |
| **0** | `NO_CHANGE_BACKGROUND` | Non-road background in both $T_1$ and $T_2$ |
| **1** | `NO_CHANGE_ROAD` | Persistent road surface in both $T_1$ and $T_2$ ($|\Delta W| < 1.5\text{ m}$) |
| **2** | `NEW_ROAD` | Road surface present at $T_2$ but absent at $T_1$ ($W_{T2} \ge 6.096\text{ m}$) |
| **3** | `REMOVED_ROAD` | Road surface present at $T_1$ but absent at $T_2$ ($W_{T1} \ge 6.096\text{ m}$) |
| **4** | `ROAD_WIDENING` | Road surface expanded at $T_2$ ($\Delta W \ge 1.5\text{ m}$ and $W_{T2} \ge 6.096\text{ m}$) |
| **5** | `ROAD_NARROWING` | Road surface narrowed at $T_2$ ($-\Delta W \ge 1.5\text{ m}$) |
| **6** | `UNCERTAIN_OCCLUSION` | Region obscured by cloud, dense tree canopy, or deep shadow |
| **255** | `NODATA` | Outside common analysis grid footprint or invalid sensor pixels |

---

## 4. Rigorous Spatial, Geographic & Temporal Partitioning Strategy

### 4.1 Prohibition of Random Neighboring Tile Splits
In remote sensing, randomly splitting contiguous $512 \times 512$ chips from the same satellite acquisition into training and validation sets introduces **massive spatial autocorrelation leakage**, yielding artificially inflated accuracy metrics ($+25\text{--}40\%$ over real-world performance).

### 4.2 GeoRoadAI Split Rules
1. **Geographic Stratification**: Train, Validation, and Test scenes are partitioned by entire distinct administrative regions or bounding boxes separated by at least $50\text{ km}$.
2. **Biomic Diversity**: Datasets must represent 5 distinct biomes:
   - *Urban/Suburban High-Density* (Complex shadows, high-rise occlusions)
   - *Rural Agricultural* (Dirt roads, seasonal crop color transitions)
   - *Forested/Montane* (Tree canopy overhangs, steep terrain slope)
   - *Arid/Desert* (Low contrast between asphalt/dirt and background sand)
   - *Coastal/Wetland* (Water reflection, high soil moisture fluctuations)
3. **Temporal Holdout**: The test split includes historical pairs with temporal baselines spanning 1 to 5 years to evaluate robustness against long-term sensor calibration drift.

---

## 5. Benchmark Dataset Survey & Domain Distinction

GeoRoadAI explicitly separates **building-change datasets** from **road-specific change datasets**:

```mermaid
graph TD
    subgraph GenericChange ["Generic & Building Change Datasets (NOT Road-Valid)"]
        L1["LEVIR-CD / LEVIR-CD+ (Building footprints only)"]
        W1["WHU-CD (Building reconstruction)"]
        D1["DSIFN-CD (Urban expansion & buildings)"]
        O1["OSCD (Urban pixel clusters, 10m Sentinel-2)"]
    end

    subgraph RoadDatasets ["Road Extraction & Road-Change Datasets"]
        S2["S2Looking (Side-looking satellite rural roads & buildings)"]
        SP["SpaceNet 3 & 5 (Road network extraction & metric routing)"]
        DG["DeepGlobe Road Extraction (High-res RGB rural/urban roads)"]
        MR["Massachusetts Roads (Aerial orthophotos, binary masks)"]
        TC["TorontoCity (Multi-attribute road boundaries & elevation)"]
    end

    subgraph GeoRoadBench ["GeoRoadAI Research Benchmark"]
        GR["GeoRoad-CD (Standardized 0.3m-1.0m Multi-Temporal Road Changes)"]
    end

    RoadDatasets --> GR
```

### 5.1 Dataset Comparative Analysis

| Dataset | Native GSD | Target Domain | Multi-Temporal? | Road Width? | Usability for GeoRoadAI |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **LEVIR-CD(+)** | $0.5\text{ m}$ | Building Changes | Yes | No | **Negative Control** (Cannot evaluate roads) |
| **WHU-CD** | $0.2\text{ m}$ | Building Changes | Yes | No | **Negative Control** (Cannot evaluate roads) |
| **S2Looking** | $0.5\text{--}0.8\text{ m}$ | Rural Infrastructure | Yes | No (Binary) | **Direct CD Baseline** (Rural road changes) |
| **SpaceNet 3** | $0.3\text{ m}$ | Road Networks | No (Single-date) | Vector Width | **Segmentation Pre-training** |
| **SpaceNet 5** | $0.5\text{ m}$ | CRESI Road Speed/Time | No (Single-date) | Multi-lane width | **Width Calibration Benchmark** |
| **DeepGlobe** | $0.5\text{ m}$ | Road Surface Masks | No (Single-date) | Implicit | **Pre-training Backbone** |
| **GeoRoad-CD** | $0.3\text{--}1.0\text{ m}$ | Road Temporal Changes | **Yes ($T_1, T_2$)** | **Explicit ($\ge 6.096\text{m}$)** | **Primary Evaluation Benchmark** |
