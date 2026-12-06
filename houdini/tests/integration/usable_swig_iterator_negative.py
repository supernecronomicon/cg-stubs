import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.value(1)
    unsafe: str = iterator.value()
    iterator.incr("bad")
    iterator.incr(1, 2)
    wrong: str = iterator.incr(1)
