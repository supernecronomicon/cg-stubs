from typing import assert_type
import hou
assert_type(hou.hmath.buildRotate((0., 0., 0.), "xyz"), hou.Matrix4)
assert_type(hou.hmath.buildRotate(hou.Vector3((0., 0., 0.)), "xyz"), hou.Matrix4)
