from typing import Literal, assert_type
import hou

def accepted() -> None:
    assert_type(hou.Vector2((1, 2)).__len__(), Literal[2])
    assert_type(hou.Vector3((1, 2, 3)).__len__(), Literal[3])
    assert_type(hou.Vector4((1, 2, 3, 4)).__len__(), Literal[4])
    assert_type(hou.Quaternion((1, 2, 3, 4)).__len__(), Literal[4])
    assert_type(len(hou.Vector2((1, 2))), int)
    assert_type(len(hou.Vector3((1, 2, 3))), int)
    assert_type(len(hou.Vector4((1, 2, 3, 4))), int)
    assert_type(len(hou.Quaternion((1, 2, 3, 4))), int)
