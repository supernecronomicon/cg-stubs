import hou

def check(point: hou.Vector3, start: hou.Vector3, end: hou.Vector3) -> None:
    point.distanceToSegment()
    point.distanceToSegment("bad", end)
    wrong_distanceToSegment: str = point.distanceToSegment(start, end)
    point.distance2ToSegment()
    point.distance2ToSegment("bad", end)
    wrong_distance2ToSegment: str = point.distance2ToSegment(start, end)
    point.pointOnSegment()
    point.pointOnSegment("bad", end)
    wrong_pointOnSegment: str = point.pointOnSegment(start, end)
