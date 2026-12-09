import hou

def incompatible(node: hou.OpNode, parm_tuple: hou.ParmTuple, /) -> None:
    pass

def exercise(node: hou.OpNode) -> None:
    node.addParmCallback(incompatible, ["typing_callback_value"])
