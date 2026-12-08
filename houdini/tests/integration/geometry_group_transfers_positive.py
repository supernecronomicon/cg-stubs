from typing import assert_type
import hou

def check(destination: hou.Geometry, donor: hou.Geometry, points: hou.PointGroup, prims: hou.PrimGroup, edges: hou.EdgeGroup) -> None:
    assert_type(destination.copyPoints(donor), None)
    assert_type(destination.copyPoints(donor, points=points), None)
    assert_type(destination.copyPrims(donor), None)
    assert_type(destination.copyPrims(donor, prims=prims), None)
    assert_type(destination.copyEdges(donor), None)
    assert_type(destination.copyEdges(donor, edges=edges), None)
    assert_type(destination.mergePoints(donor), None)
    assert_type(destination.mergePoints(donor, points=points), None)
    assert_type(destination.mergePrims(donor), None)
    assert_type(destination.mergePrims(donor, prims=prims), None)
    assert_type(destination.mergeEdges(donor), None)
    assert_type(destination.mergeEdges(donor, edges=edges), None)
