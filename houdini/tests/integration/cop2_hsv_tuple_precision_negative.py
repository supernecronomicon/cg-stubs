import hou

def check(node: hou.Cop2Node) -> None:
    short: tuple[float, float] = node.getPixelHSVByUV(0.25, 0.75)
    text: tuple[str, str, str] = node.getPixelHSVByUV(0.75, 0.25, False)
