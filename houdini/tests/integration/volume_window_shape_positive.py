from typing import assert_type
import hou
def check(volume: hou.Volume) -> None:
    assert_type(volume.dataWindowSize(), hou.Vector3)
    assert_type(volume.isHeightField(), bool)
    assert_type(volume.isSDF(), bool)
    assert_type(volume.taperX(), float)
    assert_type(volume.taperY(), float)
    assert_type(volume.visualization(), hou.EnumValue[hou.volumeVisualization])
