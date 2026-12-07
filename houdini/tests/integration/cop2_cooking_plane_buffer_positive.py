"""Static input forms; never execute without an owned current Python COP cook callback."""
import array
from typing import assert_type
import hou

def write_pixels(cop: hou.Cop2Node, raw: bytes) -> None:
    values = array.array("B", raw)
    view = memoryview(values)
    text = raw.decode("utf-8", "surrogateescape")
    assert_type(cop.setPixelsOfCookingPlaneFromString(raw), None)
    assert_type(cop.setPixelsOfCookingPlaneFromString(values), None)
    assert_type(cop.setPixelsOfCookingPlaneFromString(view), None)
    assert_type(cop.setPixelsOfCookingPlaneFromString(text), None)
