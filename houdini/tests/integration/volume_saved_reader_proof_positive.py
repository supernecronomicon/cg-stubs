from typing import assert_type
import hou

def check(volume: hou.Volume) -> None:
    assert_type(volume.voxel((0, 0, 0)), float)
    assert_type(volume.storageType(), hou.EnumValue[hou.volumeStorageType])
    assert_type(volume.channelCount(), int)
