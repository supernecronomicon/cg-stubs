import hou

def reject(vdb: hou.VDB) -> None:
    vdb.gradient(0)
    vdb.voxelRangeAsBool(0)
