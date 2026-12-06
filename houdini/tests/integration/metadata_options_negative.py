import hou


def invalid(attribute: hou.Attrib, points: hou.PointGroup, prims: hou.PrimGroup, vertices: hou.VertexGroup) -> None:
    attribute.option(0)
    attribute.options(0)
    attribute.optionType(0)
    attribute.setOption("audit", object())
    attribute.removeOption(0)
    points.option(0)
    points.options(0)
    points.optionType(0)
    points.setOption("audit", object())
    points.removeOption(0)
    prims.option(0)
    prims.options(0)
    prims.optionType(0)
    prims.setOption("audit", object())
    prims.removeOption(0)
    vertices.option(0)
    vertices.options(0)
    vertices.optionType(0)
    vertices.setOption("audit", object())
    vertices.removeOption(0)
