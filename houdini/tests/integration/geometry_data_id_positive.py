from typing import assert_type
import hou

def check(g: hou.Geometry, a: hou.Attrib, d: hou.AttribDataId) -> None:
    assert_type(g.vexAttribDataId(), tuple[int, ...])
    assert_type(g.modificationCounter(), int)
    assert_type(g.incrementModificationCounter(), None)
    assert_type(g.incrementAllDataIds(), None)
    assert_type(g.incrementDataIdsForAddOrRemove(), None)
    assert_type(g.primitiveIntrinsicsDataId(), hou.AttribDataId)
    assert_type(g.incrementPrimitiveIntrinsicsDataId(), None)
    assert_type(g.topologyDataId(), hou.AttribDataId)
    assert_type(g.incrementTopologyDataId(), None)
    assert_type(a.dataId(), hou.AttribDataId)
    assert_type(d.isValid(), bool)
    assert_type(d.vexAttribDataId(), tuple[int, ...])
