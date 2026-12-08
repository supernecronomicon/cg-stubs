from typing import assert_type
import hou
def check(vdb: hou.VDB, box: hou.BoundingBox) -> None:
    assert_type(vdb.volumeMin(), float)
    assert_type(vdb.volumeMax(), float)
    assert_type(vdb.volumeAverage(), float)
    assert_type(vdb.voxelRangeAsFloat(box), tuple[float, ...])
    assert_type(vdb.voxelSize(), hou.Vector3)
    assert_type(vdb.indexToPos((0, 0, 0)), hou.Vector3)
    assert_type(vdb.voxel((0, 0, 0)), float)
    assert_type(vdb.sample((-0.5, -0.5, -0.5)), float)
