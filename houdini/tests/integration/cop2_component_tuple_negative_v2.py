"""Annotation exclusions only, not native rejection claims."""
import hou

def check(node: hou.Cop2Node) -> None:
    wrong_length: tuple[float, float] = node.getPixelByUV("C", 0.0, 0.0, "r")
    wrong_element: tuple[str] = node.getPixelByUV("C", 0.0, 0.0, "r")
