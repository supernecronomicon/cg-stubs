import hou

def check(a: hou.Vector2, b: hou.Vector2, c: hou.Vector3, d: hou.Vector3, e: hou.Vector4, f: hou.Vector4) -> None:
    a.dot()
    a.dot("bad")
    wrong_a_dot: str = a.dot(b)
    a.distanceTo()
    a.distanceTo("bad")
    wrong_a_distanceTo: str = a.distanceTo(b)
    c.dot()
    c.dot("bad")
    wrong_c_dot: str = c.dot(d)
    c.distanceTo()
    c.distanceTo("bad")
    wrong_c_distanceTo: str = c.distanceTo(d)
    e.dot()
    e.dot("bad")
    wrong_e_dot: str = e.dot(f)
