import hou
from typing import assert_type


def contracts(geometry: hou.Geometry) -> None:
    assert_type(geometry.createNURBSCurve(), hou.Face)
    assert_type(geometry.createBezierCurve(), hou.Face)
    assert_type(geometry.createNURBSSurface(rows=4, cols=4), hou.Surface)
    assert_type(geometry.createBezierSurface(rows=4, cols=4), hou.Surface)
    assert_type(geometry.createMeshSurface(rows=4, cols=4), hou.Surface)
