import hou

def check(clip: hou.AgentClip, matrix: hou.Matrix4) -> None:
    clip.setLocalTransforms("0", [matrix])
    clip.setLocalTransforms(0, [1.0])
    generator = (value for value in (matrix,))
    clip.setLocalTransforms(0, generator)
