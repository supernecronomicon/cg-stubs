from typing import assert_type
import hou

def check(g: hou.Geometry, p: hou.Point) -> None:
    assert_type(g.createTetrahedron(), hou.Prim)
    assert_type(g.createHexahedron(), hou.Prim)
    assert_type(g.createTetrahedronInPlace(p, p, p, p), hou.Prim)
    assert_type(g.createHexahedronInPlace(p, p, p, p, p, p, p, p), hou.Prim)
