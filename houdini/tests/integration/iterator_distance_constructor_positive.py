import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator, other: hou.SwigPyIterator) -> None:
    assert_type(iterator.distance(other), int)
    assert_type(iterator.distance(x=other), int)
