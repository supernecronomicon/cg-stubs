from typing import assert_type
import hou


def checked() -> None:
    default = hou.Vector3()
    vector = hou.Vector3((1.0, 2.0, 3.0))
    other = hou.Vector3(3.0, 2.0, 1.0)
    assert_type(default, hou.Vector3)
    assert_type(len(vector), int)
    assert_type(vector[0], float)
    vector[1] = 8.0
    vector.setTo((1.0, 2.0, 3.0))
    assert_type(vector.x(), float)
    assert_type(vector.y(), float)
    assert_type(vector.z(), float)
    assert_type(vector + other, hou.Vector3)
    assert_type(vector - other, hou.Vector3)
    assert_type(-vector, hou.Vector3)
    assert_type(vector * 2.0, hou.Vector3)
    assert_type(2.0 * vector, hou.Vector3)
    assert_type(vector / 2.0, hou.Vector3)
