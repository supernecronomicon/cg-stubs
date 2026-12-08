import hou


def contracts(geometry: hou.Geometry) -> None:
    geometry.createNURBSCurve(num_points='four')
    geometry.createBezierCurve(num_points='four')
    geometry.createNURBSSurface(rows='four', cols=4)
    geometry.createBezierSurface(rows='four', cols=4)
    geometry.createMeshSurface(rows='four', cols=4)
