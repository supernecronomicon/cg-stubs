from typing import assert_type
import hou

def accepted(a: hou.Quaternion, b: hou.Quaternion) -> None:
    assert_type(a + b, hou.Quaternion)
    assert_type(a - b, hou.Quaternion)
    assert_type(a * 2.0, hou.Quaternion)
    assert_type(a.__setitem__(0, 9.0), None)
    assert_type(a.setTo((5.0, 6.0, 7.0, 8.0)), None)
