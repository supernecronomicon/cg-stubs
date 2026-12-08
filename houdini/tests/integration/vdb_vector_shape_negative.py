import hou
def check(vdb: hou.VDB) -> None:
    vdb.voxelRangeAsVector3()
    vdb.samplev()
    vdb.isEmpty(0)
    vdb.isHeightField(0)
    vdb.isSDF(0)
    vdb.taper(0)
    vdb.transform(0)
    vdb.vdbType(0)
    vdb.vertex()
    vdb.visualization(0)
