import hou


def invalid(geometry: hou.Geometry, attribute: hou.Attrib) -> None:
    geometry.findPointAttrib(0)
    geometry.findPrimAttrib(0)
    geometry.findVertexAttrib(0)
    geometry.findGlobalAttrib(0)
    geometry.pointAttribs(0)
    geometry.primAttribs(0)
    geometry.vertexAttribs(0)
    geometry.globalAttribs(include_private='bad')
    attribute.name(0)
    attribute.type(0)
    attribute.dataType(0)
    attribute.size(0)
    attribute.defaultValue(0)
    attribute.isArrayType(0)
    attribute.isTransformedAsNormal(0)
    attribute.qualifier(0)
    attribute.strings(0)
