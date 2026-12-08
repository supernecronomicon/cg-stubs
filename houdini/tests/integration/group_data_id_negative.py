import hou

def bad(pg: hou.PointGroup, prg: hou.PrimGroup, vg: hou.VertexGroup, eg: hou.EdgeGroup) -> None:
    pg.dataId(1)
    pg.incrementDataId(1)
    prg.dataId(1)
    prg.incrementDataId(1)
    vg.dataId(1)
    vg.incrementDataId(1)
    eg.dataId(1)
    eg.incrementDataId(1)
