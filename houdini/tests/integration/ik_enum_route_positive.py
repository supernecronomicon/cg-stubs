import hou
from typing import assert_type


def contracts(target: hou.ik.Target) -> None:
    assert_type(hou.ik.targetType.Position, hou.EnumValue[hou._ik_targetType])
    assert_type(hou.ik.targetType.Orientation, hou.EnumValue[hou._ik_targetType])
    assert_type(hou.ik.targetType.All, hou.EnumValue[hou._ik_targetType])
    value: hou.EnumValue[hou.ik.targetType] = hou.ik.targetType.Position
    assert_type(hou.ik.Target(target_type=value), hou.ik.Target)
    assert_type(target.setTargetType(hou.ik.targetType.All), None)
    assert_type(target.targetType(), hou.EnumValue[hou.ik.targetType])
