from typing import assert_type
import hou


def use_tuple_values(geometry: hou.Geometry) -> None:
    attribute = geometry.addAttrib(hou.attribType.Global, 'tuple_probe', (1.0, 2.0, 3.0))
    assert_type(attribute, hou.Attrib)
    geometry.setGlobalAttribValue('tuple_probe', (4.0, 5.0, 6.0))
    geometry.setGlobalAttribValue(attribute, (4.0, 5.0, 6.0))
    for key in ('tuple_probe', attribute):
        value = geometry.attribValue(key)
        assert_type(value, hou.AttribReturnType | hou._OptionDict | tuple[hou._OptionDict, ...])
        if isinstance(value, tuple):
            for component in value:
                if isinstance(component, float):
                    assert_type(component + 1.0, float)
