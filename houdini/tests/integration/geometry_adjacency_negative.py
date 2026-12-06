import hou


def invalid(point: hou.Point, vertex: hou.Vertex, edge: hou.Edge) -> None:
    point.attribType(0)
    point.vertices(0)
    point.prims(0)
    vertex.geometry(0)
    vertex.prim(0)
    vertex.point(0)
    vertex.number(0)
    vertex.linearNumber(0)
    vertex.attribType(0)
    edge.geometry(0)
    edge.points(0)
    edge.edgeId(0)
    edge.length(0)
    edge.prims(0)
