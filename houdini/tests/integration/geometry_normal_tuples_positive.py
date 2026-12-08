from typing import assert_type
import hou

def check(geometry: hou.Geometry, points: list[hou.Point], group: hou.PointGroup) -> None:
    assert_type(geometry.pointNormals(points), tuple[hou.Vector3, ...])
    assert_type(geometry.pointNormals(group), tuple[hou.Vector3, ...])
