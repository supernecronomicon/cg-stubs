from typing import assert_type
import hou


def check(m2: hou.Matrix2, m3: hou.Matrix3, m4: hou.Matrix4) -> None:
    assert_type(m2.setTo((1.0, 2.0, 3.0, 5.0)), None)
    assert_type(m2.setTo(((1.0, 2.0), (3.0, 5.0))), None)
    assert_type(m3.setTo((1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0)), None)
    assert_type(m3.setTo(((1.0, 2.0, 3.0), (4.0, 5.0, 6.0), (7.0, 8.0, 10.0))), None)
    assert_type(m4.setTo((1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 17.0)), None)
    assert_type(m4.setTo(((1.0, 2.0, 3.0, 4.0), (5.0, 6.0, 7.0, 8.0), (9.0, 10.0, 11.0, 12.0), (13.0, 14.0, 15.0, 17.0))), None)
