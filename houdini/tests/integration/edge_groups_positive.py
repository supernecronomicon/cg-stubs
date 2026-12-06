import hou
from typing import assert_type
from collections.abc import Iterator


def contracts(geometry: hou.Geometry, group: hou.EdgeGroup, edge: hou.Edge) -> None:
    assert_type(geometry.createEdgeGroup("audit"), hou.EdgeGroup)
    assert_type(geometry.findEdgeGroup("audit"), hou.EdgeGroup | None)
    assert_type(geometry.edgeGroups(), tuple[hou.EdgeGroup, ...])
    assert_type(group.geometry(), hou.Geometry)
    assert_type(group.name(), str)
    assert_type(iter(group.iterEdges()), Iterator[hou.Edge])
    assert_type(group.edges(), tuple[hou.Edge, ...])
    assert_type(group.contains(edge), bool)
    assert_type(group.add(edge), None)
    assert_type(group.remove(edge), None)
    assert_type(group.clear(), None)
    assert_type(group.destroy(), None)
    assert_type(group.edgeCount(), int)
    assert_type(group.count(), int)
    assert_type(geometry.edgeGroups(hou.groupScope.Public), tuple[hou.EdgeGroup, ...])
    assert_type(geometry.findEdgeGroup("audit", hou.groupScope.Public), hou.EdgeGroup | None)
    assert_type(group.add([edge]), None)
    assert_type(group.add(group), None)
    assert_type(group.remove([edge]), None)
    assert_type(group.remove(group), None)
