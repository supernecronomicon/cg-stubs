import hou

def check(rig: hou.AgentRig, matrix: hou.Matrix4) -> None:
    rig.setRestLocalTransforms([1.])
    hou.crowds.computeLocalTransforms(rig, [1.])
    hou.crowds.computeWorldTransforms(rig, [1.])
    hou.hmath.slerpTransforms([1.], [1.])
    hou.crowds.computeLocalTransforms("bad", [matrix])
    hou.hmath.slerpTransforms([matrix], ["bad"])
    rig.setRestLocalTransforms(x for x in [matrix])
    hou.crowds.computeLocalTransforms(rig, (x for x in [matrix]))
    hou.crowds.computeWorldTransforms(rig, (x for x in [matrix]))
    hou.hmath.slerpTransforms((x for x in [matrix]), [1.])
