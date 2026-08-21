# GeoRoadAI: Test Architecture & Verification Harness

## 1. Testing Philosophy & Quality Standards

In a scientific geospatial AI system, correctness cannot be validated by qualitative visual inspection alone. The test harness must mathematically verify:
1. **Geodetic & Metric Invariance**: Coordinate transformations and GSD calculations must match analytical WGS84 geodesic formulas within $< 10^{-6}$ precision.
2. **Width Estimation Fidelity**: On synthetic rasters with known geometric road ribbons (e.g., exactly $6.096\text{ m}$ / $8.0\text{ m}$ / $12.0\text{ m}$), the distance transform and perpendicular cross-section estimator must recover the true width within $\le 0.2\text{ m}$ error across all orientations ($0^\circ, 30^\circ, 45^\circ, 90^\circ$).
3. **Topological Graph Integrity**: Extracted graph centerlines must preserve connectivity without artificial disconnects at road intersections or false loops.
4. **Registration Error Response**: The system must demonstrably abort or flag `REGISTRATION_FAILED` when tie-point residuals exceed photogrammetric tolerance ($1.5\text{ px}$).

---

## 2. Test Suite Hierarchy

```mermaid
graph TD
    subgraph TestSuite ["GeoRoadAI Test Suite"]
        UT["Unit Tests (tests/unit/)"]
        IT["Integration Tests (tests/integration/)"]
        RT["Research & Stress Tests (tests/research/)"]
    end

    subgraph UnitDetails ["Unit Test Modules"]
        UT --> U1["test_metadata: Extraction & Provenance Tags"]
        UT --> U2["test_gsd: Metric GSD & Feasibility Logic"]
        UT --> U3["test_footprint: Overlap & Bounding Polygons"]
        UT --> U4["test_grid: Common Analysis Grid Alignment"]
        UT --> U5["test_registration: Phase Correlation & RANSAC"]
        UT --> U6["test_quality: Cloud, Shadow & Occlusion Masks"]
        UT --> U7["test_width_estimator: Distance Transform & Medial Axis"]
        UT --> U8["test_graph_builder: NetworkX Planar Topology"]
        UT --> U9["test_change_detector: Topology & Buffer Matching"]
    end

    subgraph IntegrationDetails ["Integration Test Workflows"]
        IT --> I1["test_synthetic_pipeline: Full E2E Synthetic T1->T2"]
        IT --> I2["test_cli_execution: Subcommand Verification"]
    end

    subgraph ResearchDetails ["Stress Test Verification"]
        RT --> R1["test_registration_stress: Injected Shift Response (0-10px)"]
        RT --> R2["test_resolution_stress: Multi-GSD Degradation (0.3-10m)"]
    end
```

---

## 3. Synthetic Geospatial Fixture Generator

To ensure fast, isolated, and completely reproducible testing without external satellite dependencies, `tests/fixtures/synthetic_geotiff.py` programmatically constructs georeferenced GeoTIFFs with exact physical ground truths:

```python
"""
Synthetic GeoTIFF Generator for GeoRoadAI Testing.
Creates georeferenced rasters with:
- Configurable CRS (e.g. EPSG:32610 - UTM Zone 10N)
- Configurable GSD (e.g. 0.5m/px)
- Known geometric roads:
    - Primary Highway: Width = 8.0m (Target Road >= 6.096m)
    - Rural Lane: Width = 4.0m (Non-Target Road < 6.096m)
    - Newly Constructed Highway (present only in T2)
    - Widened Road (6.0m in T1 -> 10.0m in T2)
- Added radiometric artifacts:
    - Simulated cloud patches with Gaussian blur
    - Projected tree shadows
    - Additive Gaussian sensor noise
"""
```

### 3.1 Ground Truth Road Configurations in Synthetic Scene

| Feature Name | Geometry Type | $T_1$ Width ($\text{m}$) | $T_2$ Width ($\text{m}$) | Ground Truth Change Class | Expected Acceptance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Main Arterial** | Horizontal Line | $8.0\text{ m}$ | $8.0\text{ m}$ | `UNCHANGED` | `CONFIRMED` |
| **New Bypass** | Diagonal Arc | $0.0\text{ m}$ (None) | $7.5\text{ m}$ | `NEW_ROAD` | `CONFIRMED` |
| **Widened Connector** | Vertical Line | $5.0\text{ m}$ | $9.0\text{ m}$ | `ROAD_WIDENING` | `CONFIRMED` |
| **Decommissioned Spur**| Curved Branch | $7.0\text{ m}$ | $0.0\text{ m}$ (Removed) | `REMOVED_ROAD` | `CONFIRMED` |
| **Narrow Dirt Trail** | Zigzag Path | $3.5\text{ m}$ | $3.5\text{ m}$ | `NON_TARGET_ROAD` | Filtered by width gate |
| **Canopy-Occluded Spur**| Straight Line | $8.0\text{ m}$ | $8.0\text{ m}$ (Tree Covered) | `UNCHANGED` | Tagged `OCCLUDED` (not removed) |

---

## 4. Pytest Execution Configuration

`pytest.ini` / `pyproject.toml` defines test markers and thresholds:

* `pytest -m unit`: Runs all fast, non-GPU unit tests ($< 10\text{ s}$).
* `pytest -m integration`: Runs full end-to-end synthetic pipeline workflows ($< 30\text{ s}$).
* `pytest -m research`: Runs registration and resolution stress-testing sweeps.
* **Coverage Target**: $\ge 90\%$ branch coverage across all core modules.
