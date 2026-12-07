from typing import assert_type
import hou
a = hou.Matrix4(1.)
b = hou.Matrix4(1.)
c = hou.Matrix4(1.)
assert_type(hou.hmath.combineLocalTransform(a, b, c), hou.Matrix4)
assert_type(hou.hmath.combineLocalTransform(local=a, parent_world=b, parent_local=c), hou.Matrix4)
assert_type(hou.hmath.extractLocalTransform(a, b, c), hou.Matrix4)
assert_type(hou.hmath.extractLocalTransform(world=a, target_parent_world=b, target_parent_local=c), hou.Matrix4)
