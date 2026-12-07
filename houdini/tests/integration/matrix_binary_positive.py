from typing import assert_type
import hou

a2 = hou.Matrix2()
b2 = hou.Matrix2()
assert_type(a2 + b2, hou.Matrix2)
assert_type(a2 - b2, hou.Matrix2)
assert_type(a2.preMult(b2), hou.Matrix2)
a3 = hou.Matrix3()
b3 = hou.Matrix3()
assert_type(a3 + b3, hou.Matrix3)
assert_type(a3 - b3, hou.Matrix3)
assert_type(a3.preMult(b3), hou.Matrix3)
a4 = hou.Matrix4()
b4 = hou.Matrix4()
assert_type(a4 + b4, hou.Matrix4)
assert_type(a4 - b4, hou.Matrix4)
assert_type(a4.preMult(b4), hou.Matrix4)
