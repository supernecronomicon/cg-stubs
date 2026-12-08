import hou

def bad(g: hou.Geometry, p: hou.Prim) -> None:
    g.intrinsicValueDict(1)
    p.intrinsicValueDict(1)
    p.points(1)
