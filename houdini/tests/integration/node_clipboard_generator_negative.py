import hou

def check(node: hou.Node) -> None:
    node.copyItemsToClipboard([1])
    node.copyItemsToClipboard(1)
    empty: list[hou.NetworkMovableItem] = []
    node.copyItemsToClipboard((item for item in empty))
