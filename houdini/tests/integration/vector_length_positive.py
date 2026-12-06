import hou
from typing import assert_type

def check(a: hou.Vector2, b: hou.Vector3, c: hou.Vector4) -> None:
    assert_type(a.normalized(), hou.Vector2)
    assert_type(a.length(), float)
    assert_type(a.lengthSquared(), float)
    assert_type(b.normalized(), hou.Vector3)
    assert_type(b.length(), float)
    assert_type(b.lengthSquared(), float)
    assert_type(c.normalized(), hou.Vector4)
    assert_type(c.length(), float)
    assert_type(c.lengthSquared(), float)
