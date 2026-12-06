import hou
from typing import assert_type

def check(left: hou.Vector3, right: hou.Vector3) -> None:
    assert_type(left.cross(right), hou.Vector3)
    assert_type(left.angleTo(right), float)
