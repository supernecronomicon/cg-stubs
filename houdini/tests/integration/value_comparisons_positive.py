import hou
from typing import assert_type


def check_vector2(left: hou.Vector2, other: hou.Vector2) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_vector3(left: hou.Vector3, other: hou.Vector3) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_vector4(left: hou.Vector4, other: hou.Vector4) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_matrix2(left: hou.Matrix2, other: hou.Matrix2) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_matrix3(left: hou.Matrix3, other: hou.Matrix3) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_matrix4(left: hou.Matrix4, other: hou.Matrix4) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_quaternion(left: hou.Quaternion, other: hou.Quaternion) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_boundingbox(left: hou.BoundingBox, other: hou.BoundingBox) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_boundingrect(left: hou.BoundingRect, other: hou.BoundingRect) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)

def check_color(left: hou.Color, other: hou.Color) -> None:
    assert_type(left.__eq__(other), bool)
    assert_type(left.__ne__(other), bool)
    assert_type(left.__hash__(), int)
    assert_type(left == other, bool)
    assert_type(left != other, bool)
    assert_type(hash(left), int)
