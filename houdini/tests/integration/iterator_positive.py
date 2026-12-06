from typing import assert_type
import hou


def examine(iterator: hou.SwigPyIterator, other: hou.SwigPyIterator) -> None:
    assert_type(iterator.value(), object)
    assert_type(iterator.next(), object)
    assert_type(next(iterator), object)
    assert_type(iterator.previous(), object)
    assert_type(iterator.incr(), hou.SwigPyIterator)
    assert_type(iterator.decr(n=2), hou.SwigPyIterator)
    assert_type(iterator.advance(-1), hou.SwigPyIterator)
    assert_type(iterator.copy(), hou.SwigPyIterator)
    assert_type(iter(iterator), hou.SwigPyIterator)
    assert_type(iterator.distance(other), int)
    assert_type(iterator.equal(other), bool)
    assert_type(iterator == other, bool)
    assert_type(iterator != other, bool)
    assert_type(iterator + 1, hou.SwigPyIterator)
    assert_type(iterator - other, object)
    value = iterator.value()
    if isinstance(value, str):
        assert_type(value.upper(), str)
    iterator += 1
    iterator -= 1
