import hou


def unchecked(box: hou.BoundingBox) -> None:
    box.__str__().bit_length()
    box.__repr__().bit_length()
