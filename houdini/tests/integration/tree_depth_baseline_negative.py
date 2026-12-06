import hou

def check(tree: hou.qt.TreeView) -> None:
    tree.setDepth("three")
    text: str = tree.depth()
