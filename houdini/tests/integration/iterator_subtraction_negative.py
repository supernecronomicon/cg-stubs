import hou

def check(iterator: hou.SwigPyIterator, other: hou.SwigPyIterator) -> None:
    iterator.__sub__()
    iterator.__sub__("bad")
    iterator.__sub__(1)
    iterator.__sub__(other, other)
    iterator.__sub__(other=other)
    text: str = iterator - other
