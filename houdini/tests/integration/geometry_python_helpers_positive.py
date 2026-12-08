from typing import assert_type
import hou

def check(g: hou.Geometry, p: hou.Prim) -> None:
    assert_type(g.intrinsicValueDict(), dict[str, hou.AttribReturnType])
    assert_type(p.intrinsicValueDict(), dict[str, hou.AttribReturnType | hou._OptionDict])
    assert_type(p.points(), list[hou.Point])
    geometry_count = g.intrinsicValueDict()["pointcount"]
    if isinstance(geometry_count, int):
        assert_type(geometry_count + 1, int)
    primitive_count = p.intrinsicValueDict()["vertexcount"]
    if isinstance(primitive_count, int):
        assert_type(primitive_count + 1, int)
