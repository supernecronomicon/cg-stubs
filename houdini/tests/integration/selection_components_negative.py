import hou

def bad(s: hou.Selection, g: hou.Geometry) -> None:
    s.freeze(1)
    s.invert("bad")
    s.convert("bad", hou.geometryType.Points)
    s.combine("bad", s, hou.pickModifier.Add)
    s.clear(1)
    s.selectionType(1)
    s.numSelected(1)
    s.prims("bad")
    s.points("bad")
    s.vertices("bad")
    s.edges("bad")
    s.selectionString("bad")
