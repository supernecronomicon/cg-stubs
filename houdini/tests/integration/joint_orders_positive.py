from typing import Literal, assert_type
import hou
RotationOrder = Literal["xyz", "xzy", "yxz", "yzx", "zxy", "zyx"]
skeleton = hou.ik.Skeleton()
joint = skeleton.addJoint()
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("xyz"), None)
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("xzy"), None)
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("yxz"), None)
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("yzx"), None)
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("zxy"), None)
assert_type(joint.rotationOrder(), RotationOrder)
assert_type(joint.setRotationOrder("zyx"), None)
assert_type(joint.rotationOrder(), RotationOrder)
