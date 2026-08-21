"""
QGIS Project File Generator (.qgs) for GeoRoadAI.
Automatically constructs a pre-styled QGIS project containing all
multi-temporal base rasters, road vector layers, and change categorizations.
"""

from pathlib import Path
from typing import Optional, Union


def generate_qgis_project_file(
    results_dir: Union[str, Path],
    output_qgs_path: Union[str, Path],
    project_title: str = "GeoRoadAI Road Change Inspection"
) -> Path:
    """
    Generate an XML-based .qgs QGIS project file pointing to the generated GPKG and GeoTIFF layers.
    """
    res_d = Path(results_dir).resolve()
    out_p = Path(output_qgs_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    aligned_b = (res_d / "alignment" / "aligned_before.tif").as_posix()
    aligned_a = (res_d / "alignment" / "aligned_after.tif").as_posix()
    chg_gpkg = (res_d / "change" / "road_changes.gpkg").as_posix()
    roads_a_gpkg = (res_d / "roads" / "after_roads.gpkg").as_posix()
    roads_b_gpkg = (res_d / "roads" / "before_roads.gpkg").as_posix()

    qgs_xml = f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis projectname="{project_title}" version="3.28.0">
  <title>{project_title}</title>
  <layer-tree-group>
    <customproperties/>
    <layer-tree-layer id="road_changes" name="Road Changes (NEW, REMOVED, WIDENED)" source="{chg_gpkg}|layername=road_changes" provider="ogr" checked="Qt::Checked"/>
    <layer-tree-layer id="after_roads" name="After Roads (T2 Vector)" source="{roads_a_gpkg}|layername=after" provider="ogr" checked="Qt::Checked"/>
    <layer-tree-layer id="before_roads" name="Before Roads (T1 Vector)" source="{roads_b_gpkg}|layername=before" provider="ogr" checked="Qt::Unchecked"/>
    <layer-tree-layer id="aligned_after" name="Aligned Imagery T2 (After)" source="{aligned_a}" provider="gdal" checked="Qt::Checked"/>
    <layer-tree-layer id="aligned_before" name="Aligned Imagery T1 (Before)" source="{aligned_b}" provider="gdal" checked="Qt::Checked"/>
  </layer-tree-group>
  <mapcanvas name="theMapCanvas">
    <units>meters</units>
  </mapcanvas>
</qgis>
"""

    with open(out_p, "w", encoding="utf-8") as f:
        f.write(qgs_xml)

    return out_p
