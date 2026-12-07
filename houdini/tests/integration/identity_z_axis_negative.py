import hou
identity_result: float = hou.hmath.identityTransform()
rotation_result: float = hou.hmath.buildRotateZToAxis(hou.Vector3(1.,0.,0.))
