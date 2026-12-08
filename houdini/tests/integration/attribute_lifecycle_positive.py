from typing import assert_type
import hou

def check(g: hou.Geometry, a: hou.Attrib) -> None:
    assert_type(g.addArrayAttrib(hou.attribType.Point, "value", hou.attribData.Int), hou.Attrib)
    assert_type(g.renamePointAttrib("old", "new"), None)
    assert_type(g.renamePrimAttrib("old", "new"), None)
    assert_type(g.renameVertexAttrib("old", "new"), None)
    assert_type(g.renameGlobalAttrib("old", "new"), None)
    assert_type(g.copyAttrib(a), None)
    assert_type(g.copyAttribs((a,)), None)
    assert_type(a.destroy(), None)
