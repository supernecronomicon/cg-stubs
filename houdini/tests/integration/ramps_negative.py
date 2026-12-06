import hou


def invalid(ramp: hou.Ramp) -> None:
    hou.Ramp(0)
    ramp.__eq__()
    ramp.__ne__()
    ramp.basis(0)
    ramp.colorType(0)
    ramp.isColor(0)
    ramp.keys(0)
    ramp.lookup("bad")
    ramp.setColorType(0)
    ramp.values(0)
