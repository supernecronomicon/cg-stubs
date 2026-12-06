import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator) -> None:
    assert_type(iterator.decr(), hou.SwigPyIterator)
    assert_type(iterator.decr(1), hou.SwigPyIterator)
    assert_type(iterator.advance(-1), hou.SwigPyIterator)
