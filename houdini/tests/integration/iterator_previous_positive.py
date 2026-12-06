import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator) -> None:
    assert_type(iterator.previous(), object)
