from typing import assert_type
import hou

def named(*, event_type: hou.EnumValue[hou.nodeEventType], node: hou.OpNode, parm_tuple: hou.ParmTuple | None) -> None:
    pass

def flexible(**kwargs: object) -> None:
    pass

def exercise(node: hou.OpNode) -> None:
    assert_type(node.addParmCallback(named, ["typing_callback_value"]), None)
    assert_type(node.addParmCallback(flexible, ["typing_callback_value"]), None)
