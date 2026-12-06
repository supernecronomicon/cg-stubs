import hou


def misuse(iterator: hou.SwigPyIterator) -> None:
    iterator.value().upper()
    iterator.incr("one")
    iterator.distance(1)
    iterator.equal("wrong")
    (iterator - 1).upper()
    hou.SwigPyIterator()
