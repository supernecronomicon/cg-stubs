import hou
from typing import assert_type


def contracts(point: hou.Point, vertex: hou.Vertex, edge: hou.Edge) -> None:
    assert_type(point.attribType(), hou.EnumValue[hou.attribType])
    assert_type(point.vertices(), tuple[hou.Vertex, ...])
    assert_type(point.prims(), tuple[hou.Prim, ...])
    assert_type(vertex.geometry(), hou.Geometry)
    assert_type(vertex.prim(), hou.Prim)
    assert_type(vertex.point(), hou.Point)
    assert_type(vertex.number(), int)
    assert_type(vertex.linearNumber(), int)
    assert_type(vertex.attribType(), hou.EnumValue[hou.attribType])
    assert_type(edge.geometry(), hou.Geometry)
    assert_type(edge.points(), tuple[hou.Point, ...])
    assert_type(edge.edgeId(), str)
    assert_type(edge.length(), float)
    assert_type(edge.prims(), tuple[hou.Prim, ...])
