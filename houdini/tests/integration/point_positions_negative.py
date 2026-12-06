import hou


def unchecked(geometry: hou.Geometry, point: hou.Point) -> None:
    point.setPosition("not numeric")
    geometry.createPoints(["not numeric"])
