"""Installed typing callers for geometry edit delta buffers; never executed."""
from array import array
from typing import assert_type
import hou

def exercise(delta: hou.GeometryDelta) -> None:
    values = array("f", [1.25, 2.5, 3.75])
    raw = values.tobytes()
    text = raw.decode("utf-8", errors="surrogateescape")
    assert_type(delta.setPointPositionsFromString(raw), None)
    assert_type(delta.setPointPositionsFromString(values), None)
    assert_type(delta.setPointPositionsFromString(memoryview(values)), None)
    assert_type(delta.setPointPositionsFromString(text), None)
    assert_type(delta.setPointPositionsFromString(raw, hou.numericData.Float32), None)
    assert_type(delta.setPointPositionsFromString(values, hou.numericData.Float32), None)
    assert_type(delta.setPointPositionsFromString(memoryview(values), hou.numericData.Float32), None)
    assert_type(delta.setPointPositionsFromString(text, hou.numericData.Float32), None)
