from typing import assert_type
import hou


def checked(node: hou.ApexNode) -> None:
    assert_type(node.inputsWithIndices(), list[tuple[hou.NetworkMovableItem, int | str, int | str]])
    assert_type(node.outputsWithIndices(), list[tuple[hou.NetworkMovableItem, int | str, int | str]])
