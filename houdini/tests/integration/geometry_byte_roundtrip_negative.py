import hou

def check(geometry: hou.Geometry) -> None:
    geometry.load("not bytes")
    geometry.load(7)
    geometry.load(hou.Vector3())
