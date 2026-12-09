import hou

def exercise(node: hou.OpNode) -> None:
    wrong_numeric: str = node.stampValue("absent_stamp", 1.25)
    wrong_text: float = node.stampValue("absent_stamp", "fallback")
