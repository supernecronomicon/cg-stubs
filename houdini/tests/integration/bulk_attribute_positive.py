from typing import assert_type
import hou

def check(g: hou.Geometry) -> None:
    assert_type(g.setPointFloatAttribValues("value", (1.5,)), None)
    assert_type(g.pointFloatAttribValues("value"), tuple[float, ...])
    assert_type(g.setPointIntAttribValues("value", (1,)), None)
    assert_type(g.pointIntAttribValues("value"), tuple[int, ...])
    assert_type(g.setPointStringAttribValues("value", ("value",)), None)
    assert_type(g.pointStringAttribValues("value"), tuple[str, ...])
    assert_type(g.setPrimFloatAttribValues("value", (1.5,)), None)
    assert_type(g.primFloatAttribValues("value"), tuple[float, ...])
    assert_type(g.setPrimIntAttribValues("value", (1,)), None)
    assert_type(g.primIntAttribValues("value"), tuple[int, ...])
    assert_type(g.setPrimStringAttribValues("value", ("value",)), None)
    assert_type(g.primStringAttribValues("value"), tuple[str, ...])
    assert_type(g.setVertexFloatAttribValues("value", (1.5,)), None)
    assert_type(g.vertexFloatAttribValues("value"), tuple[float, ...])
    assert_type(g.setVertexIntAttribValues("value", (1,)), None)
    assert_type(g.vertexIntAttribValues("value"), tuple[int, ...])
    assert_type(g.setVertexStringAttribValues("value", ("value",)), None)
    assert_type(g.vertexStringAttribValues("value"), tuple[str, ...])
