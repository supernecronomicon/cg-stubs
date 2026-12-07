from typing import assert_type
import hou


def check(geometry: hou.Geometry, box: hou.OrientedBoundingBox,
          rectangle: hou.OrientedBoundingRect) -> None:
    assert_type(geometry.orientedBoundingBox(), hou.OrientedBoundingBox)
    assert_type(box.center(), hou.Vector3)
    assert_type(box.sizevec(), hou.Vector3)
    assert_type(box.rotation(), hou.Matrix3)
    assert_type(box.contains((0.0, 1.0, 2.0)), bool)
    assert_type(box.contains(hou.Vector3((0.0, 1.0, 2.0))), bool)
    assert_type(box.isValid(), bool)
    assert_type(hou.OrientedBoundingRect([hou.Vector2((0.0, 1.0)),
                                         hou.Vector2((2.0, 3.0))]), hou.OrientedBoundingRect)
    assert_type(rectangle.center(), hou.Vector2)
    assert_type(rectangle.sizevec(), hou.Vector2)
    assert_type(rectangle.orientation(), hou.Matrix2)
