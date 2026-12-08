import hou
def check(vdb: hou.VDB) -> None:
    vdb.dataType(1)
    vdb.activeVoxelCount(1)
    vdb.activeVoxelBoundingBox(1)
    vdb.voxelRangeAsInt()
    vdb.voxelRange()
