from typing import assert_type
import hou

def check(g: hou.Geometry, p: hou.Prim) -> None:
    assert_type(g.primTypeNames(), tuple[str, ...])
    assert_type(g.primTypeLabels(), tuple[str, ...])
    assert_type(g.primTypeIcons(), tuple[str, ...])
    assert_type(g.intrinsicNames(), tuple[str, ...])
    assert_type(g.intrinsicValue("pointcount"), hou.AttribReturnType)
    assert_type(g.intrinsicSize("pointcount"), int)
    assert_type(g.intrinsicReadOnly("pointcount"), bool)
    assert_type(p.intrinsicNames(), tuple[str, ...])
    assert_type(p.intrinsicValue("vertexcount"), hou.AttribReturnType | hou._OptionDict)
    assert_type(p.intrinsicSize("vertexcount"), int)
    assert_type(p.intrinsicReadOnly("vertexcount"), bool)
    geometry_value = g.intrinsicValue("pointcount")
    if isinstance(geometry_value, int):
        assert_type(geometry_value + 1, int)
    primitive_value = p.intrinsicValue("vertexcount")
    if isinstance(primitive_value, int):
        assert_type(primitive_value + 1, int)
