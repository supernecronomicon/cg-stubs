from collections.abc import Iterator
from typing import assert_type
import hou


def calls(face: hou.Face, point: hou.Point) -> None:
    assert_type(face.addVertex(point), hou.Vertex)
    assert_type(face.isClosed(), bool)
    assert_type(face.setIsClosed(True), None)
    vertices = face.vertices()
    assert_type(vertices, hou._VertexTupleGenerator)
    # Static helper-protocol controls; not additional public owners or fresh native iterator proof.
    assert_type(vertices[0], hou.Vertex)
    assert_type(iter(vertices), Iterator[hou.Vertex])
