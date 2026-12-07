"""Static input forms; never execute without an owned valid serialized fixture."""
import array
from typing import assert_type
import hou

def restore(attribute: hou.NanoVDB, raw: bytes) -> None:
    values = array.array("B", raw)
    view = memoryview(values)
    text = raw.decode("utf-8", "surrogateescape")
    assert_type(attribute.setFromRawNanoVDB(raw), None)
    assert_type(attribute.setFromRawNanoVDB(values), None)
    assert_type(attribute.setFromRawNanoVDB(view), None)
    assert_type(attribute.setFromRawNanoVDB(text), None)
