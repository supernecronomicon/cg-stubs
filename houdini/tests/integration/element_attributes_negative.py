import hou


def invalid(point: hou.Point, vertex: hou.Vertex) -> None:
    point.floatAttribValue(0)
    point.floatListAttribValue(0)
    point.intAttribValue(0)
    point.intListAttribValue(0)
    point.stringAttribValue(0)
    point.stringListAttribValue(0)
    point.dictAttribValue(0)
    point.dictListAttribValue(0)
    point.attribValue(0)
    point.setAttribValue(0, 1)
    vertex.floatAttribValue(0)
    vertex.floatListAttribValue(0)
    vertex.intAttribValue(0)
    vertex.intListAttribValue(0)
    vertex.stringAttribValue(0)
    vertex.stringListAttribValue(0)
    vertex.dictAttribValue(0)
    vertex.dictListAttribValue(0)
    vertex.attribValue(0)
    vertex.setAttribValue(0, 1)
