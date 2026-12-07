from typing import assert_type
import hou

assert_type(hou.Matrix2((2.0, 0.0, 0.0, 3.0)), hou.Matrix2)
assert_type(hou.Matrix2((1.0, 1.0, 0.0, 1.0)), hou.Matrix2)
assert_type(hou.Matrix3((2.0, 0.0, 0.0, 0.0, 3.0, 0.0, 0.0, 0.0, 4.0)), hou.Matrix3)
assert_type(hou.Matrix3((1.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)), hou.Matrix3)
assert_type(hou.Matrix4((2.0, 0.0, 0.0, 0.0, 0.0, 3.0, 0.0, 0.0, 0.0, 0.0, 4.0, 0.0, 0.0, 0.0, 0.0, 5.0)), hou.Matrix4)
assert_type(hou.Matrix4((1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)), hou.Matrix4)
