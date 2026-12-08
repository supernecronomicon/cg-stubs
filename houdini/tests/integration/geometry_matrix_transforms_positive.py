from typing import assert_type
import hou

def check(geometry: hou.Geometry, prims: list[hou.Prim], group: hou.PrimGroup, matrix: hou.Matrix4) -> None:
    assert_type(geometry.transform(matrix), None)
    assert_type(geometry.transformPrims(prims, matrix), None)
    assert_type(geometry.transformPrims(group, matrix), None)
