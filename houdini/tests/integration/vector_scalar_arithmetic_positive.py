from typing import assert_type
import hou

def accepted(a: hou.Vector2, b: hou.Vector2, c: hou.Vector4, d: hou.Vector4) -> None:
    assert_type(a + b, hou.Vector2)
    assert_type(a - b, hou.Vector2)
    assert_type(a * 2.0, hou.Vector2)
    assert_type(2.0 * a, hou.Vector2)
    assert_type(a / 2.0, hou.Vector2)
    assert_type(a.__div__(2.0), hou.Vector2)
    assert_type(-a, hou.Vector2)
    assert_type(c + d, hou.Vector4)
    assert_type(c - d, hou.Vector4)
    assert_type(c * 2.0, hou.Vector4)
    assert_type(2.0 * c, hou.Vector4)
    assert_type(c / 2.0, hou.Vector4)
    assert_type(c.__div__(2.0), hou.Vector4)
