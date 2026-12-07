"""Rejected shapes; never run these callers."""
import hou

def reject(attribute: hou.NanoVDB) -> None:
    attribute.setFromRawNanoVDB([1, 2])
    attribute.setFromRawNanoVDB(1)
    attribute.setFromRawNanoVDB(1.0)
    attribute.setFromRawNanoVDB({"x": 1})
