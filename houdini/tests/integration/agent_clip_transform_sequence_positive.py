from typing import assert_type
import hou

def check(clip: hou.AgentClip, matrix: hou.Matrix4) -> None:
    assert_type(clip.setLocalTransforms(0, [matrix]), None)
    assert_type(clip.setLocalTransforms(0, (matrix,)), None)
