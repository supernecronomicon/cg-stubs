import hou

def rejected(v: hou.Vector3) -> None:
    hou.hmath.intersectPlane(1.0, v, v, v)
    hou.hmath.intersectPlane(v, v, v)
    hou.hmath.buildTransform(1.0)
    hou.hmath.buildTransform({'translate': (1., 2., 3.)}, transform_order='bad')
