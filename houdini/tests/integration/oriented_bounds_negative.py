import hou


def rejected(geometry: hou.Geometry, box: hou.OrientedBoundingBox,
             rectangle: hou.OrientedBoundingRect) -> None:
    geometry.orientedBoundingBox(1)
    box.center(1)
    box.sizevec(1)
    box.rotation(1)
    box.contains("bad")
    box.isValid(1)
    hou.OrientedBoundingRect([(0.0, 1.0)])
    rectangle.center(1)
    rectangle.sizevec(1)
    rectangle.orientation(1)
