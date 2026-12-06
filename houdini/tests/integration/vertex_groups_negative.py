import hou


def invalid(geometry: hou.Geometry, group: hou.VertexGroup) -> None:
    geometry.createVertexGroup(0)
    geometry.findVertexGroup(0)
    geometry.vertexGroups(0)
    group.geometry(0)
    group.name(0)
    group.isOrdered(0)
    group.iterVertices(0)
    group.vertices(0)
    group.contains(0)
    group.containsNumber("bad")
    group.add(0)
    group.remove(0)
    group.clear(0)
    group.destroy(0)
    group.vertexCount(0)
    group.count(0)
