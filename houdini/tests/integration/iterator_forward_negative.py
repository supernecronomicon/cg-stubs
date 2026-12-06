import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.__iter__(1)
    iterator.__next__(1)
    iterator.next(1)
    wrong: str = iterator.__iter__()
    unsafe_next: str = iterator.__next__()
    unsafe_legacy: str = iterator.next()
