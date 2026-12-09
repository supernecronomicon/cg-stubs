from typing import assert_type
import hou
import hrecipes.rtypes

def check(rig: hou.AgentRig, matrix: hou.Matrix4) -> None:
    assert_type(rig.setRestLocalTransforms([matrix]), None)
    assert_type(rig.setRestLocalTransforms((matrix,)), None)
    assert_type(hou.crowds.computeLocalTransforms(rig, [matrix]), tuple[hou.Matrix4, ...])
    assert_type(hou.crowds.computeLocalTransforms(rig, (matrix,)), tuple[hou.Matrix4, ...])
    assert_type(hou.crowds.computeWorldTransforms(rig, [matrix]), tuple[hou.Matrix4, ...])
    assert_type(hou.crowds.computeWorldTransforms(rig, (matrix,)), tuple[hou.Matrix4, ...])
    assert_type(hou.hmath.slerpTransforms([matrix], [1.]), hou.Matrix4)
    assert_type(hou.hmath.slerpTransforms((matrix,), [1.]), hou.Matrix4)
