from collections.abc import Sequence
from typing import assert_type
import hou


def checked(apex: hou.ApexNode, node: hou.Node, dot: hou.NetworkDot) -> None:
    assert_type(apex.inputsWithIndices(), list[tuple[hou.NetworkMovableItem, int, int]])
    assert_type(apex.outputsWithIndices(), list[tuple[hou.NetworkMovableItem, int, int]])
    assert_type(apex.inputsWithIndices(use_names=True), list[tuple[hou.NetworkMovableItem, str, str]])
    assert_type(apex.outputsWithIndices(use_names=True), list[tuple[hou.NetworkMovableItem, str, str]])
    node_inputs: Sequence[tuple[hou.NetworkMovableItem, int | str, int | str]] = node.inputsWithIndices()
    node_outputs: Sequence[tuple[hou.NetworkMovableItem, int | str, int | str]] = node.outputsWithIndices(use_names=True)
    dot_inputs: Sequence[tuple[hou.NetworkMovableItem, int | str, int | str]] = dot.inputsWithIndices()
    dot_outputs: Sequence[tuple[hou.NetworkMovableItem, int | str, int | str]] = dot.outputsWithIndices(use_names=True)
