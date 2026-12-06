import hou
from typing import assert_type

def check(iterator: hou.SwigPyIterator) -> None:
    assert_type(iterator.__add__(1), hou.SwigPyIterator)
    assert_type(iterator + 1, hou.SwigPyIterator)
