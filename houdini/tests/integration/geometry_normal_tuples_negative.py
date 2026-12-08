import hou

def check(geometry: hou.Geometry) -> None:
    geometry.pointNormals(7)
