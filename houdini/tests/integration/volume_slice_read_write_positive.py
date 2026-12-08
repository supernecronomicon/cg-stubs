from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.voxelSlice("xy", 0), tuple[float, ...])
    assert_type(volume.voxelSliceAsString("xz", 0), bytes)
    assert_type(volume.setVoxelSlice((1.0, 2.0), "xy", 0), None)
