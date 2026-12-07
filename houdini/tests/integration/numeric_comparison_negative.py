import hou

def rejected(a: hou.Vector2, b: hou.Vector2, c: hou.Vector3, d: hou.Vector3, e: hou.Vector4, f: hou.Vector4, g: hou.Quaternion, h: hou.Quaternion) -> None:
    a.almostEqual(object())
    a.almostEqual(b, tolerance="wrong")
    c.almostEqual(object())
    c.almostEqual(d, tolerance="wrong")
    e.almostEqual(object())
    e.almostEqual(f, tolerance="wrong")
    g.isAlmostEqual(object())
    g.isAlmostEqual(h, tolerance="wrong")
    g.almostEqual(object())
    g.almostEqual(h, tolerance="wrong")
