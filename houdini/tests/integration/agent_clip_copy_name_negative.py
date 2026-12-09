import hou


def reject(clip: hou.AgentClip, rig: hou.AgentRig, invalid_rig: object) -> None:
    hou.AgentClip(clip, rig, 17)
    hou.AgentClip(clip, invalid_rig, "copied")
