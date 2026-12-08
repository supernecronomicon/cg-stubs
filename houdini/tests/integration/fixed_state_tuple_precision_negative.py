"""Wrong tuple dimensions and element types remain rejected."""
import hou


def check(matrix2: hou.Matrix2, matrix3: hou.Matrix3, matrix4: hou.Matrix4, vector2: hou.Vector2, vector3: hou.Vector3, vector4: hou.Vector4) -> None:
    matrix2_wrong_length: tuple[float, float, float] = matrix2.__getstate__()
    matrix3_wrong_length: tuple[float, float, float, float, float, float, float, float] = matrix3.__getstate__()
    matrix4_wrong_length: tuple[float, float, float, float, float, float, float, float, float, float, float, float, float, float, float] = matrix4.__getstate__()
    vector2_wrong_length: tuple[float] = vector2.__getstate__()
    vector3_wrong_length: tuple[float, float] = vector3.__getstate__()
    vector4_wrong_length: tuple[float, float, float] = vector4.__getstate__()
    matrix2_wrong_items: tuple[str, ...] = matrix2.__getstate__()
    matrix3_wrong_items: tuple[str, ...] = matrix3.__getstate__()
    matrix4_wrong_items: tuple[str, ...] = matrix4.__getstate__()
    vector2_wrong_items: tuple[str, ...] = vector2.__getstate__()
    vector3_wrong_items: tuple[str, ...] = vector3.__getstate__()
    vector4_wrong_items: tuple[str, ...] = vector4.__getstate__()
