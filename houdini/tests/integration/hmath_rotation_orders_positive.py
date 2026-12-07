from typing import assert_type
import hou
assert_type(hou.hmath.buildRotate(0., 0., 0.), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "xyz"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "xzy"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "yxz"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "yzx"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "zxy"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(0., 0., 0., "zyx"), hou.Matrix4)
assert_type(hou.hmath.buildRotate((0., 0., 0.)), hou.Matrix4)
assert_type(hou.hmath.buildRotate(hou.Vector3((0., 0., 0.))), hou.Matrix4)
