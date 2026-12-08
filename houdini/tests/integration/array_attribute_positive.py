from typing import assert_type
import hou

def check(g: hou.Geometry) -> None:
    assert_type(g.pointFloatListAttribValues("array"), tuple[tuple[float, ...], ...])
    assert_type(g.pointIntListAttribValues("array"), tuple[tuple[int, ...], ...])
    assert_type(g.pointStringListAttribValues("array"), tuple[tuple[str, ...], ...])
    assert_type(g.primFloatListAttribValues("array"), tuple[tuple[float, ...], ...])
    assert_type(g.primIntListAttribValues("array"), tuple[tuple[int, ...], ...])
    assert_type(g.primStringListAttribValues("array"), tuple[tuple[str, ...], ...])
    assert_type(g.vertexFloatListAttribValues("array"), tuple[tuple[float, ...], ...])
    assert_type(g.vertexIntListAttribValues("array"), tuple[tuple[int, ...], ...])
    assert_type(g.vertexStringListAttribValues("array"), tuple[tuple[str, ...], ...])
