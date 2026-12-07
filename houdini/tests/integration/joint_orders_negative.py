from typing import Literal
import hou
skeleton = hou.ik.Skeleton()
joint = skeleton.addJoint()
joint.setRotationOrder("invalid")
wrong: Literal["invalid"] = joint.rotationOrder()
