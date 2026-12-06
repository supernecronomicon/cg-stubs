import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator) -> None:
    assert_type(iterator.__iter__(), hou.SwigPyIterator)
    assert_type(iterator.__next__(), object)
    assert_type(iterator.next(), object)
