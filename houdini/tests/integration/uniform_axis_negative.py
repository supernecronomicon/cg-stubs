import hou
scale_result: float = hou.hmath.buildUniformScale(2.0)
rotation_result: float = hou.hmath.buildRotateAboutAxis(hou.Vector3(1.,0.,0.),180.)
