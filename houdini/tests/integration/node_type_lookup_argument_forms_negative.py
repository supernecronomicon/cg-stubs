import hou

def exercise(category: hou.NodeTypeCategory) -> None:
    hou.nodeType(category)
    hou.nodeType("Sop", "null")
    hou.nodeType(category, None)
    hou.nodeType("Sop/null", None)
