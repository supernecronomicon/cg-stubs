from typing import assert_type
import hou

m2 = hou.Matrix2()
assert_type(m2.setToIdentity(), None)
assert_type(m2.setToZero(), None)
m3 = hou.Matrix3()
assert_type(m3.setToIdentity(), None)
assert_type(m3.setToZero(), None)
m4 = hou.Matrix4()
assert_type(m4.setToIdentity(), None)
assert_type(m4.setToZero(), None)
