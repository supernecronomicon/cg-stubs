from typing import assert_type
import hou
assert_type(hou.hmath.buildRotateLookAt(hou.Vector3((0.,0.,0.)), hou.Vector3((0.,0.,-1.)), hou.Vector3((0.,1.,0.))), hou.Matrix4)
assert_type(hou.hmath.buildRotateLookAt(_from=hou.Vector3((0.,0.,0.)), to=hou.Vector3((1.,0.,0.)), up=hou.Vector3((0.,1.,0.))), hou.Matrix4)
