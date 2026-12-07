"""Installed misuse callers; never executed."""
import hou

def exercise(attribute: hou.DetachedAttrib) -> None:
    attribute.setFromRawDetachedAttrib([2.5])
    attribute.setFromRawDetachedAttrib(1)
    attribute.setFromRawDetachedAttrib(1.25)
    attribute.setFromRawDetachedAttrib({"x": 2.5})
