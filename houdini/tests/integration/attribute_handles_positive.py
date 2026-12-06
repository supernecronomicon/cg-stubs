import hou
from typing import assert_type


def contracts(geometry: hou.Geometry, attribute: hou.Attrib) -> None:
    assert_type(geometry.findPointAttrib('integer'), hou.Attrib | None)
    assert_type(geometry.findPrimAttrib('floating'), hou.Attrib | None)
    assert_type(geometry.findVertexAttrib('normal'), hou.Attrib | None)
    assert_type(geometry.findGlobalAttrib('text'), hou.Attrib | None)
    assert_type(geometry.pointAttribs(), tuple[hou.Attrib, ...])
    assert_type(geometry.primAttribs(), tuple[hou.Attrib, ...])
    assert_type(geometry.vertexAttribs(), tuple[hou.Attrib, ...])
    assert_type(geometry.globalAttribs(include_private=False), tuple[hou.Attrib, ...])
    assert_type(attribute.name(), str)
    assert_type(attribute.type(), hou.EnumValue[hou.attribType])
    assert_type(attribute.dataType(), hou.EnumValue[hou.attribData])
    assert_type(attribute.size(), int)
    assert_type(attribute.defaultValue(), hou.AttribReturnType | None)
    assert_type(attribute.isArrayType(), bool)
    assert_type(attribute.isTransformedAsNormal(), bool)
    assert_type(attribute.qualifier(), str)
    assert_type(attribute.strings(), tuple[str, ...])
    found = geometry.findPointAttrib('integer')
    if found is not None:
        assert_type(found, hou.Attrib)
        assert_type(found.name(), str)
    default = attribute.defaultValue()
    if isinstance(default, str):
        assert_type(default.upper(), str)
