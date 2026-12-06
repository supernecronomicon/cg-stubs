import hou
from typing import assert_type

def check(left2: hou.Matrix2, right2: hou.Matrix2, left3: hou.Matrix3, right3: hou.Matrix3, left4: hou.Matrix4, right4: hou.Matrix4) -> None:
    assert_type(left2.isAlmostEqual(right2), bool)
    assert_type(left2.isAlmostEqual(right2, tolerance=0.25), bool)
    assert_type(left3.isAlmostEqual(right3), bool)
    assert_type(left3.isAlmostEqual(right3, tolerance=0.25), bool)
    assert_type(left4.isAlmostEqual(right4), bool)
    assert_type(left4.isAlmostEqual(right4, tolerance=0.25), bool)
