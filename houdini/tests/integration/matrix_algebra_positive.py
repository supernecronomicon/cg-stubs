import hou
from typing import assert_type

def check(a: hou.Matrix2, b: hou.Matrix3, c: hou.Matrix4) -> None:
    assert_type(a.determinant(), float)
    assert_type(a.transposed(), hou.Matrix2)
    assert_type(a.inverted(), hou.Matrix2)
    assert_type(b.determinant(), float)
    assert_type(b.transposed(), hou.Matrix3)
    assert_type(b.inverted(), hou.Matrix3)
    assert_type(c.determinant(), float)
    assert_type(c.transposed(), hou.Matrix4)
    assert_type(c.inverted(), hou.Matrix4)
