import hou

def rejected(a: hou.Quaternion) -> None:
    a.__add__(object())
    a.__sub__(object())
    a.__mul__(object())
    a.__setitem__(0, "bad")
    a.setTo(("bad", 6.0, 7.0, 8.0))
