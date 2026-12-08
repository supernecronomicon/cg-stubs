from typing import assert_type
import hou

def check(s: hou.Selection, g: hou.Geometry) -> None:
    assert_type(s.freeze(), hou.Selection)
    assert_type(s.invert(g), None)
    assert_type(s.convert(g, hou.geometryType.Points, False), None)
    assert_type(s.combine(g, s, hou.pickModifier.Add), None)
    assert_type(s.clear(), None)
    assert_type(s.selectionType(), hou.EnumValue[hou.geometryType])
    assert_type(s.numSelected(), int)
    assert_type(s.prims(g), tuple[hou.Prim, ...])
    assert_type(s.points(g), tuple[hou.Point, ...])
    assert_type(s.vertices(g), tuple[hou.Vertex, ...])
    assert_type(s.edges(g), tuple[hou.Edge, ...])
    assert_type(s.selectionString(g, True, False, False), str)
