from typing import assert_type
import hou

def check(geometry: hou.Geometry) -> None:
    assert_type(geometry.globPoints('0 2'), tuple[hou.Point, ...])
    assert_type(geometry.globPoints('audit_point', ordered=True), tuple[hou.Point, ...])
    assert_type(geometry.globPrims('audit_prim'), tuple[hou.Prim, ...])
    assert_type(geometry.globVertices('audit_vertex'), tuple[hou.Vertex, ...])
    assert_type(geometry.globEdges('audit_edge'), tuple[hou.Edge, ...])
