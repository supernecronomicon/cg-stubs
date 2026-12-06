from typing import assert_type
import hou

def check(tree: hou.qt.TreeView) -> None:
    assert_type(tree.depth(), int)
    assert_type(tree.setDepth(3), None)
