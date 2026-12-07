"""Rejected shapes; never run these callers."""
import hou

def reject(cop: hou.Cop2Node) -> None:
    cop.setPixelsOfCookingPlaneFromString([1, 2])
    cop.setPixelsOfCookingPlaneFromString(1)
    cop.setPixelsOfCookingPlaneFromString(1.0)
    cop.setPixelsOfCookingPlaneFromString({"x": 1})
