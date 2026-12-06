import hou


def invalid_vector2(value: hou.Vector2) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_vector3(value: hou.Vector3) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_vector4(value: hou.Vector4) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_matrix2(value: hou.Matrix2) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_matrix3(value: hou.Matrix3) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_matrix4(value: hou.Matrix4) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_quaternion(value: hou.Quaternion) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_boundingbox(value: hou.BoundingBox) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_boundingrect(value: hou.BoundingRect) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)

def invalid_color(value: hou.Color) -> None:
    value.__eq__()
    value.__ne__()
    value.__hash__(0)
