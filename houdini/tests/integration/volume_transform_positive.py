from typing import assert_type
import hou
def check(volume: hou.Volume, matrix: hou.Matrix4) -> None:
    assert_type(volume.setTransform(matrix), None)
    assert_type(volume.transform(), hou.Matrix3)
    assert_type(volume.vertex(0), hou.Vertex)
