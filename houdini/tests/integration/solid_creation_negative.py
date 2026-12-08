import hou

def check(g: hou.Geometry, p: hou.Point) -> None:
    g.createTetrahedronInPlace("wrong", p, p, p)
    g.createHexahedronInPlace("wrong", p, p, p, p, p, p, p)
