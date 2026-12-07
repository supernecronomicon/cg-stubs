"""Installed typing callers for documented volume buffers; never executed."""
from array import array
from typing import assert_type
import hou

def exercise(volume: hou.Volume) -> None:
    values = array("f", [1.25])
    raw = values.tobytes()
    text = raw.decode("utf-8", errors="surrogateescape")
    assert_type(volume.setAllVoxelsFromString(raw), None)
    assert_type(volume.setAllVoxelsFromString(values), None)
    assert_type(volume.setAllVoxelsFromString(memoryview(values)), None)
    assert_type(volume.setAllVoxelsFromString(text), None)
    assert_type(volume.setVoxelSliceFromString(raw, "xy", 0), None)
    assert_type(volume.setVoxelSliceFromString(values, "xy", 0), None)
    assert_type(volume.setVoxelSliceFromString(memoryview(values), "xy", 0), None)
    assert_type(volume.setVoxelSliceFromString(text, "xy", 0), None)
