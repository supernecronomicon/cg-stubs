import hou
from typing import assert_type

def check(matrix: hou.Matrix4) -> None:
    assert_type(matrix.extractRotationMatrix3(), hou.Matrix3)
