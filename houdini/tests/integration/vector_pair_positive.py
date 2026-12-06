import hou
from typing import assert_type

def check(a: hou.Vector2, b: hou.Vector2, c: hou.Vector3, d: hou.Vector3, e: hou.Vector4, f: hou.Vector4) -> None:
    assert_type(a.dot(b), float)
    assert_type(a.distanceTo(b), float)
    assert_type(c.dot(d), float)
    assert_type(c.distanceTo(d), float)
    assert_type(e.dot(f), float)
