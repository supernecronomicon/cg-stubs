from typing import assert_type
import hou

def accepted() -> None:
    q = hou.Quaternion((1, 2, 3, 4))
    assert_type(q, hou.Quaternion)
    assert_type(q[0], float)
    assert_type(q[1], float)
    assert_type(q[2], float)
    assert_type(q[3], float)
