import hou


def calls(face: hou.Face, vertices: hou._VertexTupleGenerator) -> None:
    face.addVertex("not a point")
    face.setIsClosed("closed")
    face.isClosed(1)
    vertices["first"]
