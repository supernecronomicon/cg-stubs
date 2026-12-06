from typing import assert_type
import hou


def checked() -> None:
    box = hou.BoundingBox(0.0, 1.0, 2.0, 4.0, 5.0, 6.0)
    assert_type(box, hou.BoundingBox)
    other = hou.BoundingBox()
    other.setTo((0.0, 1.0, 2.0, 4.0, 5.0, 6.0))
    assert_type(box.minvec(), hou.Vector3)
    assert_type(box.maxvec(), hou.Vector3)
    assert_type(box.sizevec(), hou.Vector3)
    assert_type(box.center(), hou.Vector3)
    assert_type(box.isValid(), bool)
    assert_type(box.contains((2.0, 3.0, 4.0)), bool)
    box.enlargeToContain((-2.0, 8.0, 3.0))
    box.enlargeToContain(other)
