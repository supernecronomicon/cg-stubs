import hou
from typing import assert_type

def check(point: hou.Vector3, start: hou.Vector3, end: hou.Vector3) -> None:
    assert_type(point.distanceToSegment(start, end), float)
    assert_type(point.distance2ToSegment(start, end), float)
    assert_type(point.pointOnSegment(start, end), hou.Vector3)
