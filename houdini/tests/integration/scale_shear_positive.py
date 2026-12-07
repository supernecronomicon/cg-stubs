from typing import assert_type
import hou
assert_type(hou.hmath.buildScale(2.0, 3.0, 4.0), hou.Matrix4)
assert_type(hou.hmath.buildScale((2.0, 3.0, 4.0)), hou.Matrix4)
assert_type(hou.hmath.buildScale(hou.Vector3((2.0, 3.0, 4.0))), hou.Matrix4)
assert_type(hou.hmath.buildShear(1.0, 2.0, 3.0), hou.Matrix4)
assert_type(hou.hmath.buildShear((1.0, 2.0, 3.0)), hou.Matrix4)
assert_type(hou.hmath.buildShear(hou.Vector3((1.0, 2.0, 3.0))), hou.Matrix4)
