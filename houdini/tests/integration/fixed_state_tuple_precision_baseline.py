"""Six exact result controls and six existing variadic-compatible assignments."""
from typing import assert_type
import hou


def check(matrix2: hou.Matrix2, matrix3: hou.Matrix3, matrix4: hou.Matrix4, vector2: hou.Vector2, vector3: hou.Vector3, vector4: hou.Vector4) -> None:
    assert_type(matrix2.__getstate__(), tuple[float, float, float, float])
    assert_type(matrix3.__getstate__(), tuple[float, float, float, float, float, float, float, float, float])
    assert_type(matrix4.__getstate__(), tuple[float, float, float, float, float, float, float, float, float, float, float, float, float, float, float, float])
    assert_type(vector2.__getstate__(), tuple[float, float])
    assert_type(vector3.__getstate__(), tuple[float, float, float])
    assert_type(vector4.__getstate__(), tuple[float, float, float, float])
    matrix2_compatible: tuple[float, ...] = matrix2.__getstate__()
    matrix3_compatible: tuple[float, ...] = matrix3.__getstate__()
    matrix4_compatible: tuple[float, ...] = matrix4.__getstate__()
    vector2_compatible: tuple[float, ...] = vector2.__getstate__()
    vector3_compatible: tuple[float, ...] = vector3.__getstate__()
    vector4_compatible: tuple[float, ...] = vector4.__getstate__()
