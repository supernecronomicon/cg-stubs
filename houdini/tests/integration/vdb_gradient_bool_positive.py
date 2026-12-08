from typing import assert_type
import hou

def check(vdb: hou.VDB, box: hou.BoundingBox) -> None:
    assert_type(vdb.gradient((0., 0., 0.)), hou.Vector3)
    assert_type(vdb.voxelRangeAsBool(box), tuple[bool, ...])
