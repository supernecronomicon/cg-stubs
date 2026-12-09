import hou

def check(points: list[hou.Vector2]) -> None:
    hou.OrientedBoundingRect([1.0])
    hou.OrientedBoundingRect(1)
    hou.OrientedBoundingRect(point for point in points)
