from typing import assert_type
import hou
def check(vdb: hou.VDB, box: hou.BoundingBox) -> None:
    assert_type(vdb.dataType(), hou.EnumValue[hou.vdbData])
    assert_type(vdb.activeVoxelCount(), int)
    assert_type(vdb.activeVoxelBoundingBox(), hou.BoundingBox)
    assert_type(vdb.voxelRangeAsInt(box), tuple[int, ...])
    assert_type(vdb.voxelRange(box), tuple[bool, ...] | tuple[int, ...] | tuple[float, ...] | tuple[hou.Vector3, ...])
