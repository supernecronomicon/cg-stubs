import hou

def rejected(q: hou.Quaternion) -> None:
    wrong_constructor: str = hou.Quaternion((1, 2, 3, 4))
    wrong_component: str = q[0]
