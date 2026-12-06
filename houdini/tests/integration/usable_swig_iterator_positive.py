import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator) -> None:
    assert_type(iterator.value(), object)
    assert_type(iterator.incr(), hou.SwigPyIterator)
    assert_type(iterator.incr(1), hou.SwigPyIterator)
