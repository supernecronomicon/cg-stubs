import hou
def check(vdb: hou.VDB) -> None:
    vdb.volumeMin(1)
    vdb.volumeMax(1)
    vdb.volumeAverage(1)
    vdb.voxelRangeAsFloat()
    vdb.voxelSize(1)
    vdb.indexToPos()
    vdb.voxel()
    vdb.sample()
