import hou

def check(node: hou.Node) -> None:
    node.deleteItems([1])
    node.deleteItems(1)
    node.deleteItems([], disable_safety_checks='yes')
    empty: list[hou.NetworkMovableItem] = []
    node.deleteItems((item for item in empty))
