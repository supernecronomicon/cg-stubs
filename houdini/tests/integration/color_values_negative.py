import hou


def invalid(color: hou.Color) -> None:
    hou.Color(object())
    color.rgb(0)
    color.hsv(0)
    color.hsl(0)
    color.xyz(0)
    color.lab(0)
    color.tmi(0)
    color.setRGB(0)
    color.setHSV(0)
    color.setHSL(0)
    color.setXYZ(0)
    color.setLAB(0)
    color.setTMI(0)
