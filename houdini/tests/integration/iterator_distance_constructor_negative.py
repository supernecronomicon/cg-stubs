import hou

def check(iterator: hou.SwigPyIterator, other: hou.SwigPyIterator) -> None:
    iterator.distance()
    iterator.distance(1)
    text: str = iterator.distance(other)
    hou.SwigPyIterator()
