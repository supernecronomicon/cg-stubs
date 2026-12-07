"""Finite installed callers; checked without running Houdini."""
from array import array
from typing import assert_type
import hou

def exercise(attribute: hou.DetachedAttrib) -> None:
    raw = b"\x00\x00\x20\x40"
    floats = array("f", [2.5])
    view = memoryview(floats)
    text = raw.decode("utf-8", "surrogateescape")
    assert_type(attribute.setFromRawDetachedAttrib(raw), None)
    assert_type(attribute.setFromRawDetachedAttrib(floats), None)
    assert_type(attribute.setFromRawDetachedAttrib(view), None)
    assert_type(attribute.setFromRawDetachedAttrib(text), None)
