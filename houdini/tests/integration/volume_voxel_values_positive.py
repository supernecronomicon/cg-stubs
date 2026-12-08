from typing import assert_type
import hou

def check(geometry: hou.Geometry, volume: hou.Volume, box: hou.BoundingBox, values: list[float]) -> None:
    assert_type(geometry.createVolume(2, 3, 4), hou.Volume)
    assert_type(geometry.createVolume(2, 3, 4, box), hou.Volume)
    assert_type(volume.setAllVoxels(values), None)
    assert_type(volume.allVoxels(), tuple[float, ...])
    assert_type(volume.allVoxelsAsString(), bytes)
    assert_type(volume.voxelSize(), hou.Vector3)
