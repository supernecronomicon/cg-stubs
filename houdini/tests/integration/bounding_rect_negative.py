import hou


def invalid(rect: hou.BoundingRect) -> None:
    hou.BoundingRect("bad")
    rect.isAlmostEqual("bad")
    rect.isValid(0)
    rect.setTo("bad")
    rect.translate("bad")
    rect.scale("bad")
    rect.expand("bad")
    rect.min(0)
    rect.max(0)
    rect.size(0)
    rect.center(0)
    rect.getOffsetToAvoid("bad")
    rect.enlargeToContain("bad")
    rect.intersect("bad")
    rect.intersects("bad")
    rect.contains("bad")
    rect.closestPoint("bad")
