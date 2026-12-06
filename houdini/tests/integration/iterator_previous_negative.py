import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.previous(1)
    unsafe: str = iterator.previous()
