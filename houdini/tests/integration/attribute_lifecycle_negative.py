import hou

def check(g: hou.Geometry) -> None:
    g.addArrayAttrib(hou.attribType.Point, 1, hou.attribData.Int)
    g.renamePointAttrib(1, "new")
    g.renamePrimAttrib(1, "new")
    g.renameVertexAttrib(1, "new")
    g.renameGlobalAttrib(1, "new")
    g.copyAttrib("wrong")
    g.copyAttribs(("wrong",))
