import hou


def exercise(geometry: hou.Geometry, invalid_geometry: object) -> None:
    hou.AgentShapeLibrary(geometry, 17)
    hou.AgentShapeLibrary(invalid_geometry, "loaded")
