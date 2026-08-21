"""
Road Network Vectorization and GeoPackage Exporter for GeoRoadAI.
Extracts continuous geospatial LineString centerlines from raster skeletons,
computes metric attributes, and writes layered OGC GeoPackages and GeoJSON.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import geopandas as gpd
import networkx as nx
import numpy as np
import rasterio
from rasterio.transform import xy
from shapely.geometry import LineString, MultiLineString

from georoadai.core.types import TARGET_ROAD_MIN_WIDTH_METERS, RoadClass
from georoadai.geometry.skeleton import extract_road_skeleton, find_skeleton_junctions_and_endpoints
from georoadai.geometry.width_estimator import compute_euclidean_distance_transform, estimate_segment_widths


def pixel_to_geo_coords(coords_rc: List[Tuple[int, int]], transform: rasterio.Affine) -> List[Tuple[float, float]]:
    """Convert (row, col) pixel coordinates into (x, y) geospatial coordinates."""
    geo_pts = []
    for r, c in coords_rc:
        gx, gy = xy(transform, r, c)
        geo_pts.append((gx, gy))
    return geo_pts


def build_road_graph_from_skeleton(skeleton_mask: np.ndarray) -> nx.Graph:
    """Build an 8-connected graph from binary skeleton pixels."""
    g = nx.Graph()
    rows, cols = np.where(skeleton_mask > 0)
    for r, c in zip(rows, cols):
        g.add_node((int(r), int(c)))
        # Check 8-neighbors
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < skeleton_mask.shape[0] and 0 <= nc < skeleton_mask.shape[1]:
                    if skeleton_mask[nr, nc] > 0:
                        g.add_edge((int(r), int(c)), (int(nr), int(nc)))
    return g


def extract_road_segments_from_graph(graph: nx.Graph) -> List[List[Tuple[int, int]]]:
    """
    Decompose skeleton graph into simple path segments between junctions/endpoints.
    """
    segments = []
    visited_edges = set()

    # Identify junctions (degree != 2)
    special_nodes = [node for node in graph.nodes() if graph.degree(node) != 2]

    if not special_nodes:
        # Loop or isolated component
        for comp in nx.connected_components(graph):
            subg = graph.subgraph(comp)
            nodes = list(subg.nodes())
            if len(nodes) >= 3:
                # Trace cycle
                cycle = list(nodes)
                segments.append(cycle)
        return segments

    for start_node in special_nodes:
        for neighbor in graph.neighbors(start_node):
            edge = tuple(sorted([start_node, neighbor]))
            if edge in visited_edges:
                continue

            # Trace path
            path = [start_node, neighbor]
            visited_edges.add(edge)
            current = neighbor
            prev = start_node

            while graph.degree(current) == 2:
                next_nodes = [n for n in graph.neighbors(current) if n != prev]
                if not next_nodes:
                    break
                nxt = next_nodes[0]
                next_edge = tuple(sorted([current, nxt]))
                if next_edge in visited_edges:
                    break
                visited_edges.add(next_edge)
                path.append(nxt)
                prev = current
                current = nxt

            if len(path) >= 2:
                segments.append(path)

    return segments


def vectorize_road_mask(
    mask_raster_path: Union[str, Path],
    output_gpkg_path: Optional[Union[str, Path]] = None,
    output_geojson_path: Optional[Union[str, Path]] = None,
    target_min_width_m: float = TARGET_ROAD_MIN_WIDTH_METERS,
    min_length_m: float = 10.0,
    tag: str = "roads"
) -> gpd.GeoDataFrame:
    """
    Vectorize binary road raster into a fully attributed GeoPandas GeoDataFrame.
    Calculates exact metric lengths, widths, and target road classifications.
    """
    with rasterio.open(mask_raster_path) as src:
        mask = src.read(1)
        transform = src.transform
        crs = src.crs
        gsd_m = abs(transform.a)

    # 1. Distance transform & Skeleton
    edt_m = compute_euclidean_distance_transform(mask, gsd_m)
    skeleton = extract_road_skeleton(mask)

    # 2. Graph & Segments
    graph = build_road_graph_from_skeleton(skeleton)
    raw_segments = extract_road_segments_from_graph(graph)

    features = []
    road_idx = 1

    for seg_rc in raw_segments:
        width_metrics = estimate_segment_widths(seg_rc, edt_m, gsd_m, target_min_width_m=target_min_width_m)
        
        # Filter tiny spurious specks
        if width_metrics.length_m < min_length_m and width_metrics.pixel_count < 4:
            continue

        geo_coords = pixel_to_geo_coords(seg_rc, transform)
        if len(geo_coords) >= 2:
            geom = LineString(geo_coords)
        else:
            continue

        features.append({
            "road_id": f"ROAD_{tag.upper()}_{road_idx:05d}",
            "geometry": geom,
            "length_m": round(width_metrics.length_m, 2),
            "min_width_m": round(width_metrics.min_width_m, 2),
            "mean_width_m": round(width_metrics.mean_width_m, 2),
            "median_width_m": round(width_metrics.median_width_m, 2),
            "max_width_m": round(width_metrics.max_width_m, 2),
            "is_target_road": bool(width_metrics.is_target_road),
            "road_class": width_metrics.road_class.value,
            "confidence": 0.95 if width_metrics.is_target_road else 0.70,
            "status": "CONFIRMED" if width_metrics.is_target_road else "PROBABLE",
            "gsd_m": round(gsd_m, 3),
        })
        road_idx += 1

    if not features:
        # Create empty GeoDataFrame with expected schema
        gdf = gpd.GeoDataFrame(
            columns=[
                "road_id", "geometry", "length_m", "min_width_m", "mean_width_m",
                "median_width_m", "max_width_m", "is_target_road", "road_class",
                "confidence", "status", "gsd_m"
            ],
            crs=crs
        )
    else:
        gdf = gpd.GeoDataFrame(features, crs=crs)

    # Save to disk
    if output_gpkg_path is not None:
        p_gpkg = Path(output_gpkg_path)
        p_gpkg.parent.mkdir(parents=True, exist_ok=True)
        gdf.to_file(p_gpkg, driver="GPKG", layer=tag)

    if output_geojson_path is not None:
        p_json = Path(output_geojson_path)
        p_json.parent.mkdir(parents=True, exist_ok=True)
        gdf.to_file(p_json, driver="GeoJSON")

    return gdf
