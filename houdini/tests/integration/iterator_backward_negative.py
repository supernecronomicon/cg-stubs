import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.decr("bad")
    iterator.decr(1, 2)
    iterator.advance()
    iterator.advance("bad")
    wrong_decr: str = iterator.decr(1)
    wrong_advance: str = iterator.advance(-1)
