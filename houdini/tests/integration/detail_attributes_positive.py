import hou
from typing import assert_type


def contracts(geometry: hou.Geometry, attribute: hou.Attrib) -> None:
    assert_type(geometry.floatAttribValue("audit"), float)
    assert_type(geometry.floatAttribValue(attribute), float)
    assert_type(geometry.floatListAttribValue("audit"), tuple[float, ...])
    assert_type(geometry.floatListAttribValue(attribute), tuple[float, ...])
    assert_type(geometry.intAttribValue("audit"), int)
    assert_type(geometry.intAttribValue(attribute), int)
    assert_type(geometry.intListAttribValue("audit"), tuple[int, ...])
    assert_type(geometry.intListAttribValue(attribute), tuple[int, ...])
    assert_type(geometry.stringAttribValue("audit"), str)
    assert_type(geometry.stringAttribValue(attribute), str)
    assert_type(geometry.stringListAttribValue("audit"), tuple[str, ...])
    assert_type(geometry.stringListAttribValue(attribute), tuple[str, ...])
    assert_type(geometry.dictAttribValue("audit"), hou._OptionDict)
    assert_type(geometry.dictAttribValue(attribute), hou._OptionDict)
    assert_type(geometry.dictListAttribValue("audit"), tuple[hou._OptionDict, ...])
    assert_type(geometry.dictListAttribValue(attribute), tuple[hou._OptionDict, ...])
