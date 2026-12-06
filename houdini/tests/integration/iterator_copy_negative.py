import hou

def check(original: hou.SwigPyIterator, clone: hou.SwigPyIterator) -> None:
    original.copy(1)
    original.equal()
    original.equal("bad")
    original.equal(clone, 1)
    original.__eq__()
    original.__ne__()
    wrong0: str = original.copy()
    wrong1: str = original.equal(clone)
    wrong2: str = original.__eq__(clone)
    wrong3: str = original.__ne__(clone)
