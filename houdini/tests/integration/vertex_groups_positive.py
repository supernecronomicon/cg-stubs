import hou
from typing import assert_type
from collections.abc import Iterator


def contracts(geometry: hou.Geometry, group: hou.VertexGroup, vertex: hou.Vertex) -> None:
    assert_type(geometry.createVertexGroup("audit"), hou.VertexGroup)
    assert_type(geometry.findVertexGroup("audit"), hou.VertexGroup | None)
    assert_type(geometry.vertexGroups(), tuple[hou.VertexGroup, ...])
    assert_type(group.geometry(), hou.Geometry)
    assert_type(group.name(), str)
    assert_type(group.isOrdered(), bool)
    assert_type(iter(group.iterVertices()), Iterator[hou.Vertex])
    assert_type(group.vertices(), tuple[hou.Vertex, ...])
    assert_type(group.contains(vertex), bool)
    assert_type(group.containsNumber(0), bool)
    assert_type(group.add(vertex), None)
    assert_type(group.remove(vertex), None)
    assert_type(group.clear(), None)
    assert_type(group.destroy(), None)
    assert_type(group.vertexCount(), int)
    assert_type(group.count(), int)
    assert_type(geometry.createVertexGroup("ordered", is_ordered=True), hou.VertexGroup)
    assert_type(geometry.vertexGroups(hou.groupScope.Public), tuple[hou.VertexGroup, ...])
    assert_type(geometry.findVertexGroup("audit", hou.groupScope.Public), hou.VertexGroup | None)
    assert_type(group.add([vertex]), None)
    assert_type(group.add(group), None)
    assert_type(group.remove([vertex]), None)
    assert_type(group.remove(group), None)
