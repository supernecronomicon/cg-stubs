from typing import assert_type
import hou

def accepted() -> None:
    assert_type(len(hou.Vector2()), int)
    assert_type(len(hou.Vector2((1, 2))), int)
    assert_type(len(hou.Vector4()), int)
    assert_type(len(hou.Vector4((1, 2, 3, 4))), int)
