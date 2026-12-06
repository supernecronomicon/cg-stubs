import hou

def check(iterator: hou.SwigPyIterator) -> None:
    iterator.__iadd__()
    iterator.__iadd__("bad")
    iterator.__isub__()
    iterator.__isub__("bad")
    wrong0: str = iterator.__iadd__(1)
    wrong1: str = iterator.__isub__(1)
