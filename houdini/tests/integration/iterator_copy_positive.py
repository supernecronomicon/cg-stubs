import hou
from typing import assert_type

def check(original: hou.SwigPyIterator, clone: hou.SwigPyIterator) -> None:
    assert_type(original.copy(), hou.SwigPyIterator)
    assert_type(original.equal(clone), bool)
    assert_type(original.__eq__(clone), bool)
    assert_type(original.__ne__(clone), bool)
