from typing import assert_type
import hou


def exercise(geometry: hou.Geometry, optional_name: str | None) -> None:
    assert_type(hou.AgentShapeLibrary(geometry), hou.AgentShapeLibrary)
    assert_type(hou.AgentShapeLibrary(geometry, "loaded"), hou.AgentShapeLibrary)
    hou.AgentShapeLibrary(geometry, None)
    hou.AgentShapeLibrary(geometry, optional_name)
