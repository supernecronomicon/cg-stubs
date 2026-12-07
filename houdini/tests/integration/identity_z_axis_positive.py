from typing import assert_type
import hou
assert_type(hou.hmath.identityTransform(), hou.Matrix4)
assert_type(hou.hmath.buildRotateZToAxis(hou.Vector3(0.,0.,1.)), hou.Matrix4)
assert_type(hou.hmath.buildRotateZToAxis(hou.Vector3(1.,0.,0.)), hou.Matrix4)
