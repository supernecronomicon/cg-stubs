from typing import assert_type
import hou

def exercise(node: hou.OpNode) -> None:
    assert_type(node.stampValue("absent_stamp", 1.25), float)
    assert_type(node.stampValue("absent_stamp", 7), float)
    assert_type(node.stampValue("absent_stamp", "fallback"), str)
