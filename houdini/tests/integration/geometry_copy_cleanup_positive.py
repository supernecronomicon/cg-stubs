import hou
from typing import assert_type


def contracts(source: hou.Geometry, points: tuple[hou.Point, ...], point_group: hou.PointGroup,
              prims: tuple[hou.Prim, ...], prim_group: hou.PrimGroup) -> None:
    assert_type(hou.Geometry(), hou.Geometry)
    assert_type(hou.Geometry(source), hou.Geometry)
    assert_type(hou.Geometry(geo=source, clone_data_ids=True), hou.Geometry)
    assert_type(source.createPolygon(), hou.Polygon)
    assert_type(source.createPolygon(is_closed=False), hou.Polygon)
    assert_type(source.createPolygons(((0, 1, 2),)), tuple[hou.Polygon, ...])
    assert_type(source.createPolygons((points,), False), tuple[hou.Polygon, ...])
    assert_type(source.copy(source), None)
    assert_type(source.copy(source, clone_data_ids=True, prims=None), None)
    assert_type(source.merge(source), None)
    assert_type(source.merge(source, clone_data_ids=False, prims=None), None)
    assert_type(source.freeze(), hou.Geometry)
    assert_type(source.freeze(read_only=True, clone_data_ids=True), hou.Geometry)
    assert_type(source.deletePoints(points), None)
    assert_type(source.deletePoints(point_group), None)
    assert_type(source.deletePrims(prims, keep_points=False), None)
    assert_type(source.deletePrims(prim_group, keep_points=True), None)
    assert_type(source.clear(), None)
