"""Four exact metadata results and four variadic-compatible assignments."""
from typing import assert_type
import hou


def check(layer: hou.ImageLayer) -> None:
    assert_type(layer.pixelScale(), tuple[float, float])
    assert_type(layer.cameraPosition(), tuple[float, float, float])
    assert_type(layer.clippingRange(), tuple[float, float])
    assert_type(layer.shutter(), tuple[float, float])
    scale_compatible: tuple[float, ...] = layer.pixelScale()
    position_compatible: tuple[float, ...] = layer.cameraPosition()
    clipping_compatible: tuple[float, ...] = layer.clippingRange()
    shutter_compatible: tuple[float, ...] = layer.shutter()
