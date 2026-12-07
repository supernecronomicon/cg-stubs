import hou

def reject(a: hou.Vector2, b: hou.Vector4) -> None:
    a["bad"]
    a[0] = "bad"
    b["bad"]
    b[0] = "bad"
