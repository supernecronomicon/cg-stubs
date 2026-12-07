import hou

def check_invalid_forms() -> None:
    hou.hmath.rand("invalid")
    hou.hmath.rand()
