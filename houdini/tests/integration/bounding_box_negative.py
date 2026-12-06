import hou


def unchecked(box: hou.BoundingBox) -> None:
    box.setTo("not numeric")
    box.contains("not numeric")
    box.enlargeToContain("not numeric")
