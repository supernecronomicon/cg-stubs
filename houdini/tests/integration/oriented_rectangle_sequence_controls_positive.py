from typing import assert_type
import hou

def check(points: list[hou.Vector2]) -> None:
    assert_type(hou.OrientedBoundingRect(points), hou.OrientedBoundingRect)
    assert_type(hou.OrientedBoundingRect(tuple(points)), hou.OrientedBoundingRect)
