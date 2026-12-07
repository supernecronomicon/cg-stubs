import hou

def rejected(a: hou.Vector2, c: hou.Vector4) -> None:
    a.__add__(object())
    a.__sub__(object())
    a.__mul__(object())
    a.__rmul__(object())
    a.__truediv__(object())
    a.__div__(object())
    a.__neg__(object())
    c.__add__(object())
    c.__sub__(object())
    c.__mul__(object())
    c.__rmul__(object())
    c.__truediv__(object())
    c.__div__(object())
