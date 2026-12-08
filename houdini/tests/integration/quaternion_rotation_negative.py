import hou

def bad(q: hou.Quaternion, v: hou.Vector3) -> None:
    q.setToRotationMatrix("bad")
    q.setToAngleAxis("bad", (0.0, 0.0, 1.0))
    q.setToVectors("bad", v)
    q.setToEulerRotates((0.0, 0.0, 90.0), "invalid")
    q.slerp(q, "bad")
    q.extractRotationMatrix3(1)
    q.extractAngleAxis(1)
    q.extractEulerRotates("invalid")
    q.rotate("bad")
