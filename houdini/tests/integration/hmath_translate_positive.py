from typing import assert_type
import hou
assert_type(hou.hmath.buildTranslate(1., 2., 3.), hou.Matrix4)
assert_type(hou.hmath.buildTranslate((1., 2., 3.)), hou.Matrix4)
assert_type(hou.hmath.buildTranslate(hou.Vector3((1., 2., 3.))), hou.Matrix4)
