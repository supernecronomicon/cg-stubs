from typing import assert_type
import hou

def check(q: hou.Quaternion, v: hou.Vector3, m: hou.Matrix3) -> None:
    assert_type(q.setToRotationMatrix(m), None)
    assert_type(q.setToAngleAxis(90.0, (0.0, 0.0, 1.0)), None)
    assert_type(q.setToVectors(v, v), None)
    assert_type(q.setToEulerRotates((0.0, 0.0, 90.0), "xyz"), None)
    assert_type(q.slerp(q, 0.5), hou.Quaternion)
    assert_type(q.extractRotationMatrix3(), hou.Matrix3)
    assert_type(q.extractAngleAxis(), tuple[float, hou.Vector3])
    assert_type(q.extractEulerRotates("xyz"), hou.Vector3)
    assert_type(q.rotate(v), hou.Vector3)
