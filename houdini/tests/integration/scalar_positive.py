"""Type-check only: scalar attribute creation, changes and reads by name and handle."""
from typing import assert_type

import hou


def use_attributes(geometry: hou.Geometry) -> None:
    integer = geometry.addAttrib(hou.attribType.Global, 'integer', 11)
    floating = geometry.addAttrib(hou.attribType.Global, 'float', 2.75)
    string = geometry.addAttrib(hou.attribType.Global, 'string', 'before')
    assert_type(integer, hou.Attrib)
    assert_type(floating, hou.Attrib)
    assert_type(string, hou.Attrib)
    geometry.setGlobalAttribValue('integer', 23)
    geometry.setGlobalAttribValue(integer, 23)
    geometry.setGlobalAttribValue('float', 4.5)
    geometry.setGlobalAttribValue(floating, 4.5)
    geometry.setGlobalAttribValue('string', 'after')
    geometry.setGlobalAttribValue(string, 'after')
    for key in ('integer', 'float', 'string', integer, floating, string):
        value = geometry.attribValue(key)
        assert_type(value, hou.AttribReturnType | hou._OptionDict | tuple[hou._OptionDict, ...])
        if isinstance(value, int):
            assert_type(value, int)
        elif isinstance(value, float):
            assert_type(value, float)
        elif isinstance(value, str):
            assert_type(value, str)
