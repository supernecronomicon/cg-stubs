import hou

def check(left: hou.Vector3, right: hou.Vector3) -> None:
    left.cross()
    left.cross("bad")
    wrong_cross: str = left.cross(right)
    left.angleTo()
    left.angleTo("bad")
    wrong_angleTo: str = left.angleTo(right)
