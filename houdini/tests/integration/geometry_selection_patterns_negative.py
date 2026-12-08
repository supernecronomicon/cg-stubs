import hou

def check(geometry: hou.Geometry) -> None:
    geometry.globPoints(7)
    geometry.globPoints('audit_point', ordered='yes')
    geometry.globPrims(7)
    geometry.globVertices(7)
    geometry.globEdges(7)
