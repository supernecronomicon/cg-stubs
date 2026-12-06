import hou

def check(left2: hou.Matrix2, right2: hou.Matrix2, left3: hou.Matrix3, right3: hou.Matrix3, left4: hou.Matrix4, right4: hou.Matrix4) -> None:
    left2.isAlmostEqual()
    left2.isAlmostEqual("bad")
    left2.isAlmostEqual(right2, tolerance="bad")
    wrong2: str = left2.isAlmostEqual(right2)
    left3.isAlmostEqual()
    left3.isAlmostEqual("bad")
    left3.isAlmostEqual(right3, tolerance="bad")
    wrong3: str = left3.isAlmostEqual(right3)
    left4.isAlmostEqual()
    left4.isAlmostEqual("bad")
    left4.isAlmostEqual(right4, tolerance="bad")
    wrong4: str = left4.isAlmostEqual(right4)
