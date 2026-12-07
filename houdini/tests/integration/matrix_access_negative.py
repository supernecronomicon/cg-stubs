import hou

def rejected(a: hou.Matrix2, b: hou.Matrix3, c: hou.Matrix4) -> None:
    a.at("0", 1)
    a.at(0, 1.5)
    a.setAt(0, 1, object())
    a.setAt(0, 1)
    a.at(0, 1, 2)
    b.at("0", 1)
    b.at(0, 1.5)
    b.setAt(0, 1, object())
    b.setAt(0, 1)
    b.at(0, 1, 2)
    c.at("0", 1)
    c.at(0, 1.5)
    c.setAt(0, 1, object())
    c.setAt(0, 1)
    c.at(0, 1, 2)
