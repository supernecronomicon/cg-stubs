import hou

def check(matrix: hou.Matrix4) -> None:
    matrix.extractRotationMatrix3(0)
    wrong: str = matrix.extractRotationMatrix3()
