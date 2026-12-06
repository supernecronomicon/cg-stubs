from typing import assert_type
import hou


def checked(box: hou.BoundingBox) -> None:
    assert_type(box.__str__(), str)
    assert_type(box.__repr__(), str)
    assert_type(str(box), str)
    assert_type(repr(box), str)
