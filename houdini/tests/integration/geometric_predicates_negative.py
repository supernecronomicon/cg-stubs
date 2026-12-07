import hou
orient2d_result: str = hou.hmath.orient2d((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
orient3d_result: str = hou.hmath.orient3d((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
inCircle_result: str = hou.hmath.inCircle((0.0, 0.0), (2.0, 0.0), (0.0, 2.0), (1.0, 1.0))
inSphere_result: str = hou.hmath.inSphere((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 2.0, 0.0), (0.0, 0.0, 2.0), (1.0, 1.0, 1.0))
