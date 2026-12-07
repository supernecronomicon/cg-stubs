import hou

def check(node: hou.Node, dot: hou.NetworkDot) -> None:
    node.inputsWithIndices(use_names="names")
    wrong_indices_node_inputsWithIndices: list[tuple[hou.NetworkMovableItem, int, int]] = node.inputsWithIndices(use_names=True)
    wrong_names_node_inputsWithIndices: list[tuple[hou.NetworkMovableItem, str, str]] = node.inputsWithIndices()
    node.outputsWithIndices(use_names="names")
    wrong_indices_node_outputsWithIndices: list[tuple[hou.NetworkMovableItem, int, int]] = node.outputsWithIndices(use_names=True)
    wrong_names_node_outputsWithIndices: list[tuple[hou.NetworkMovableItem, str, str]] = node.outputsWithIndices()
    dot.inputsWithIndices(use_names="names")
    wrong_indices_dot_inputsWithIndices: list[tuple[hou.NetworkMovableItem, int, int]] = dot.inputsWithIndices(use_names=True)
    wrong_names_dot_inputsWithIndices: list[tuple[hou.NetworkMovableItem, str, str]] = dot.inputsWithIndices()
    dot.outputsWithIndices(use_names="names")
    wrong_indices_dot_outputsWithIndices: list[tuple[hou.NetworkMovableItem, int, int]] = dot.outputsWithIndices(use_names=True)
    wrong_names_dot_outputsWithIndices: list[tuple[hou.NetworkMovableItem, str, str]] = dot.outputsWithIndices()
