import hou
from typing import assert_type


def contracts(ramp: hou.Ramp, other: hou.Ramp) -> None:
    assert_type(hou.Ramp(), hou.Ramp)
    assert_type(hou.Ramp((hou.rampBasis.Linear, hou.rampBasis.Linear), (0.0, 1.0), (2.5, 4.5)), hou.Ramp)
    assert_type(hou.Ramp((hou.rampBasis.Linear, hou.rampBasis.Linear), (0.0, 1.0), ((0.0, 0.0, 0.0), (1.0, 0.0, 0.2))), hou.Ramp)
    assert_type(ramp.__eq__(other), bool)
    assert_type(ramp.__ne__(other), bool)
    assert_type(ramp.basis(), tuple[hou.EnumValue[hou.rampBasis], ...])
    assert_type(ramp.colorType(), hou.EnumValue[hou.colorType])
    assert_type(ramp.isColor(), bool)
    assert_type(ramp.keys(), tuple[float, ...])
    assert_type(ramp.lookup(0.5), float | tuple[float, float, float])
    assert_type(ramp.setColorType(hou.colorType.HSV), None)
    assert_type(ramp.values(), tuple[float, ...] | tuple[tuple[float, float, float], ...])
    assert_type(ramp == other, bool)
    assert_type(ramp != other, bool)
