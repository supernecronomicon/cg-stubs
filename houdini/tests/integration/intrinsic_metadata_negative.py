import hou

def check(g: hou.Geometry, p: hou.Prim) -> None:
    g.intrinsicValue(1)
    g.intrinsicSize(1)
    g.intrinsicReadOnly(1)
    p.intrinsicValue(1)
    p.intrinsicSize(1)
    p.intrinsicReadOnly(1)
