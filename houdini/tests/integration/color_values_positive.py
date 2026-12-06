import hou
from typing import assert_type


def contracts(color: hou.Color) -> None:
    assert_type(hou.Color(), hou.Color)
    assert_type(hou.Color((0.25, 0.5, 0.75)), hou.Color)
    assert_type(hou.Color(0.25, 0.5, 0.75), hou.Color)
    assert_type(color.rgb(), tuple[float, float, float])
    assert_type(color.hsv(), tuple[float, float, float])
    assert_type(color.hsl(), tuple[float, float, float])
    assert_type(color.xyz(), tuple[float, float, float])
    assert_type(color.lab(), tuple[float, float, float])
    assert_type(color.tmi(), tuple[float, float, float])
    assert_type(color.setRGB((0.25, 0.5, 0.75)), None)
    assert_type(color.setHSV((0.25, 0.5, 0.75)), None)
    assert_type(color.setHSL((0.25, 0.5, 0.75)), None)
    assert_type(color.setXYZ((0.25, 0.5, 0.75)), None)
    assert_type(color.setLAB((0.25, 0.5, 0.75)), None)
    assert_type(color.setTMI((0.25, 0.5, 0.75)), None)
