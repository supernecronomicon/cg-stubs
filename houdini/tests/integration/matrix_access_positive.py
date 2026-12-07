from typing import assert_type
import hou

def check(a: hou.Matrix2, b: hou.Matrix3, c: hou.Matrix4) -> None:
    assert_type(a.at(0, 1), float)
    assert_type(a.setAt(0, 1, -7), None)
    assert_type(a.setAt(1, 0, 9.75), None)
    assert_type(b.at(0, 1), float)
    assert_type(b.setAt(0, 1, -7), None)
    assert_type(b.setAt(1, 0, 9.75), None)
    assert_type(c.at(0, 1), float)
    assert_type(c.setAt(0, 1, -7), None)
    assert_type(c.setAt(1, 0, 9.75), None)
