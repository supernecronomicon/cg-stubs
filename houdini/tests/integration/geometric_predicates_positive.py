from typing import assert_type
import hou
assert_type(hou.hmath.orient2d((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)), float)
assert_type(hou.hmath.orient2d((0.0, 0.0), (1.0, 0.0), (0.0, -1.0)), float)
assert_type(hou.hmath.orient2d((0.0, 0.0), (1.0, 0.0), (0.5, 0.0)), float)
assert_type(hou.hmath.orient3d((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), float)
assert_type(hou.hmath.orient3d((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)), float)
assert_type(hou.hmath.orient3d((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.25, 0.25, 0.0)), float)
assert_type(hou.hmath.inCircle((0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (1.0, 1.0)), float)
assert_type(hou.hmath.inCircle((0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (3.0, 3.0)), float)
assert_type(hou.hmath.inCircle((0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (0.0, 0.0)), float)
assert_type(hou.hmath.inSphere((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 2.0, 0.0), (0.0, 0.0, 2.0), (1.0, 1.0, 1.0)), float)
assert_type(hou.hmath.inSphere((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 2.0, 0.0), (0.0, 0.0, 2.0), (3.0, 3.0, 3.0)), float)
assert_type(hou.hmath.inSphere((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 2.0, 0.0), (0.0, 0.0, 2.0), (0.0, 0.0, 0.0)), float)
