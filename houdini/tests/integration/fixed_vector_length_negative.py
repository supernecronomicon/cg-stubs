from typing import Literal
import hou

def rejected(a: hou.Vector2, b: hou.Vector3, c: hou.Vector4, d: hou.Quaternion) -> None:
    wrong_a: Literal[99] = a.__len__()
    wrong_b: Literal[99] = b.__len__()
    wrong_c: Literal[99] = c.__len__()
    wrong_d: Literal[99] = d.__len__()
