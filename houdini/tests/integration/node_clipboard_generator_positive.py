from typing import assert_type
import hou

def check(node: hou.Node) -> None:
    assert_type(node.copyItemsToClipboard([]), None)
    assert_type(node.copyItemsToClipboard(()), None)
