import hou

def check(geometry: hou.Geometry, prims: list[hou.Prim], group: hou.PrimGroup, point: hou.Point, point_group: hou.PointGroup, matrix: hou.Matrix4) -> None:
    geometry.transform(7)
    geometry.transform(hou.Matrix3())
    geometry.transformPrims([point], matrix)
    geometry.transformPrims(point_group, matrix)
    geometry.transformPrims(prims, hou.Matrix3())
    geometry.transformPrims(group, 7)
