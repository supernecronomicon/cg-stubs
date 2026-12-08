from typing import assert_type
import hou

def check(pg: hou.PointGroup, prg: hou.PrimGroup, vg: hou.VertexGroup, eg: hou.EdgeGroup) -> None:
    assert_type(pg.dataId(), hou.AttribDataId)
    assert_type(pg.incrementDataId(), None)
    assert_type(prg.dataId(), hou.AttribDataId)
    assert_type(prg.incrementDataId(), None)
    assert_type(vg.dataId(), hou.AttribDataId)
    assert_type(vg.incrementDataId(), None)
    assert_type(eg.dataId(), hou.AttribDataId)
    assert_type(eg.incrementDataId(), None)
