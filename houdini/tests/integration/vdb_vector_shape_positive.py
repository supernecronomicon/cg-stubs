from typing import assert_type
import hou
def check(vdb: hou.VDB, box: hou.BoundingBox) -> None:
    assert_type(vdb.voxelRangeAsVector3(box), tuple[hou.Vector3, ...])
    assert_type(vdb.samplev((-.5,-.5,-.5)), hou.Vector3)
    assert_type(vdb.isEmpty(), bool)
    assert_type(vdb.isHeightField(), bool)
    assert_type(vdb.isSDF(), bool)
    assert_type(vdb.taper(), float)
    assert_type(vdb.transform(), hou.Matrix3)
    assert_type(vdb.vdbType(), hou.EnumValue[hou.vdbType])
    assert_type(vdb.vertex(0), hou.Vertex)
    assert_type(vdb.visualization(), hou.EnumValue[hou.volumeVisualization])
