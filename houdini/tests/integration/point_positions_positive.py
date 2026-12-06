from typing import assert_type
import hou


def checked(geometry: hou.Geometry) -> None:
    first = geometry.createPoint()
    assert_type(first, hou.Point)
    first.setPosition((1.0, 2.0, 3.0))
    created = geometry.createPoints([(4.0, 5.0, 6.0), (7.0, 8.0, 9.0)])
    assert_type(created, tuple[hou.Point, ...])
    assert_type(geometry.points(), tuple[hou.Point, ...])
    for point in geometry.iterPoints():
        assert_type(point, hou.Point)
        assert_type(point.position(), hou.Vector3)
        assert_type(point.number(), int)
        assert_type(point.geometry(), hou.Geometry)
