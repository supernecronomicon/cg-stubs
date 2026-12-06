import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.__add__()
    iterator.__add__("bad")
    iterator.__add__(1, 2)
    iterator.__add__(1, extra=2)
    text: str = iterator + 1
    iterator.__add__(n=1)
