import hou


def invalid(geometry: hou.Geometry, group: hou.EdgeGroup) -> None:
    geometry.createEdgeGroup(0)
    geometry.findEdgeGroup(0)
    geometry.edgeGroups(0)
    group.geometry(0)
    group.name(0)
    group.iterEdges(0)
    group.edges(0)
    group.contains(0)
    group.add(0)
    group.remove(0)
    group.clear(0)
    group.destroy(0)
    group.edgeCount(0)
    group.count(0)
