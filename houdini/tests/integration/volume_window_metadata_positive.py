from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.hasWindow(), bool)
    assert_type(volume.clearWindow(), None)
    assert_type(volume.dataWindowOffset(), hou.Vector3)
    assert_type(volume.displayWindowOffset(), hou.Vector3)
    assert_type(volume.displayWindowSize(), hou.Vector3)
    assert_type(volume.windowVoxelScale(), hou.Vector3)
    assert_type(volume.setDataWindowOffset((1.25, -2.5, 3.75)), None)
    assert_type(volume.setDisplayWindowOffset((-4.0, 5.0, -6.0)), None)
    assert_type(volume.setDisplayWindowSize((8.0, 16.0, 32.0)), None)
    assert_type(volume.setWindowVoxelScale((2.0, 4.0, 8.0)), None)
