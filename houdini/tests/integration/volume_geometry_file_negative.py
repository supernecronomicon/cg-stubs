import hou

def check(geometry: hou.Geometry) -> None:
    geometry.saveToFile(7)
    geometry.loadFromFile(7)
