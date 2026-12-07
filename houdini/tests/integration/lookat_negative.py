import hou

def check_invalid_forms() -> None:
    hou.hmath.buildRotateLookAt(1.0, hou.Vector3((0.,0.,-1.)), hou.Vector3((0.,1.,0.)))
    hou.hmath.buildRotateLookAt(hou.Vector3((0.,0.,0.)), hou.Vector3((1.,0.,0.)))
