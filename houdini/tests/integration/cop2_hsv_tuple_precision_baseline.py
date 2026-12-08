from typing import assert_type
import hou

def check(node: hou.Cop2Node) -> None:
    assert_type(node.getPixelHSVByUV(0.25, 0.75), tuple[float, float, float])
    broad: tuple[float, ...] = node.getPixelHSVByUV(0.75, 0.25, False)
