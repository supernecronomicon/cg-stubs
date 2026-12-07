"""Installed misuse callers; never executed."""
import hou

def exercise(delta: hou.GeometryDelta) -> None:
    delta.setPointPositionsFromString([1.25, 2.5, 3.75])
    delta.setPointPositionsFromString(1)
    delta.setPointPositionsFromString(1.25)
    delta.setPointPositionsFromString({"x": 1.25})
    delta.setPointPositionsFromString(b"", "Float32")
    delta.setPointPositionsFromString(b"", 1)
