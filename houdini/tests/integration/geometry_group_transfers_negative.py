import hou

def check(destination: hou.Geometry, donor: hou.Geometry) -> None:
    destination.copyPoints(7)
    destination.copyPoints(donor, points='bad')
    destination.copyPrims(7)
    destination.copyPrims(donor, prims='bad')
    destination.copyEdges(7)
    destination.copyEdges(donor, edges='bad')
    destination.mergePoints(7)
    destination.mergePoints(donor, points='bad')
    destination.mergePrims(7)
    destination.mergePrims(donor, prims='bad')
    destination.mergeEdges(7)
    destination.mergeEdges(donor, edges='bad')
