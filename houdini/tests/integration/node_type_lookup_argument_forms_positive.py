from typing import assert_type
import hou

def exercise(category: hou.NodeTypeCategory) -> None:
    assert_type(hou.nodeType("Sop/null"), hou.NodeType | None)
    assert_type(hou.nodeType(category, "null"), hou.NodeType | None)
