from typing import assert_type
import hou

def check() -> None:
    a = hou.Vector2((1.0, 2.0))
    b = hou.Vector4((1.0, 2.0, 3.0, 4.0))
    assert_type(hou.Vector2(), hou.Vector2)
    assert_type(a, hou.Vector2)
    assert_type(a[-1], float)
    assert_type(a.__setitem__(0, 9.0), None)
    assert_type(a.setTo((5.0, 6.0)), None)
    assert_type(hou.Vector4(), hou.Vector4)
    assert_type(b, hou.Vector4)
    assert_type(b[-1], float)
    assert_type(b.__setitem__(0, 9.0), None)
    assert_type(b.setTo((5.0, 6.0, 7.0, 8.0)), None)
