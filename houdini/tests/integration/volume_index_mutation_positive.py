from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.isValidIndex((0, 0, 0)), bool)
    assert_type(volume.isValidIndex((-1, 0, 0)), bool)
    assert_type(volume.setVoxel((0, 0, 0), 8.5), None)
    assert_type(volume.setVoxel((1, 2, 3), -9.25), None)
