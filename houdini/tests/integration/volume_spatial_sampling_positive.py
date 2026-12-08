from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.indexToPos((1, 1, 1)), hou.Vector3)
    assert_type(volume.sample((0.125, -0.125, 0.125)), float)
    assert_type(volume.gradient((0.0, 0.0, 0.0)), hou.Vector3)
