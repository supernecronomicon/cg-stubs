from typing import assert_type
import hou

def check() -> None:
    origin = hou.Vector3((0., 0., 0.))
    normal = hou.Vector3((0., 0., 1.))
    start = hou.Vector3((2., 3., 4.))
    direction = hou.Vector3((0., 0., -1.))
    assert_type(hou.hmath.intersectPlane(origin, normal, start, direction), hou.Vector3)
    assert_type(hou.hmath.intersectPlane(plane_point=hou.Vector3((1., 0., 0.)), plane_dir=hou.Vector3((1., 0., 0.)), line_origin=hou.Vector3((-3., 5., 7.)), line_dir=hou.Vector3((-1., 0., 0.))), hou.Vector3)
    values = {'translate': (2., 3., 4.), 'rotate': (0., 0., 0.), 'scale': (1., 1., 1.), 'shear': (0., 0., 0.), 'pivot': (0., 0., 0.), 'pivot_rotate': (0., 0., 0.)}
    assert_type(hou.hmath.buildTransform(values), hou.Matrix4)
    scaled = {**values, 'translate': (0., 0., 0.), 'scale': (2., 3., 4.)}
    assert_type(hou.hmath.buildTransform(scaled, transform_order='trs', rotate_order='zyx'), hou.Matrix4)
