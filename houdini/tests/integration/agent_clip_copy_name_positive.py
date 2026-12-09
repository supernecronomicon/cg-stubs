from typing import assert_type
import hou


def exercise(clip: hou.AgentClip, rig: hou.AgentRig, optional_name: str | None) -> None:
    assert_type(hou.AgentClip(clip, rig), hou.AgentClip)
    assert_type(hou.AgentClip(clip, rig, "copied"), hou.AgentClip)
    hou.AgentClip(clip, rig, None)
    hou.AgentClip(clip, rig, optional_name)
