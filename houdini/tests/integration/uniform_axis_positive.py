from typing import assert_type
import hou
assert_type(hou.hmath.buildUniformScale(2.0), hou.Matrix4)
assert_type(hou.hmath.buildUniformScale(-1.0), hou.Matrix4)
assert_type(hou.hmath.buildRotateAboutAxis(hou.Vector3(1.,0.,0.),180.), hou.Matrix4)
assert_type(hou.hmath.buildRotateAboutAxis(hou.Vector3(0.,0.,1.),180.), hou.Matrix4)
