"""Static callers only; never execute this file against an image."""
from typing import assert_type
import hou

def check(node: hou.Cop2Node, component: str) -> None:
    assert_type(node.getPixelByUV("C", 0.0, 0.0, "r"), tuple[float])
    assert_type(node.getPixelByUV("C", 0.0, 0.0, component="g"), tuple[float])
    assert_type(node.getPixelByUV("C", 0.0, 0.0, "b", False), tuple[float])
    assert_type(node.getPixelByUV("A", 0.0, 0.0, component="A", interpolate=True), tuple[float])
    assert_type(node.getPixelByUV("C", 0.0, 0.0), tuple[float, ...])
    assert_type(node.getPixelByUV("C", 0.0, 0.0, None), tuple[float, ...])
    assert_type(node.getPixelByUV("C", 0.0, 0.0, ""), tuple[float, ...])
    assert_type(node.getPixelByUV("C", 0.0, 0.0, component), tuple[float, ...])
