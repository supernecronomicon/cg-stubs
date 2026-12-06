import hou


def invalid(geometry: hou.Geometry) -> None:
    geometry.floatAttribValue(0)
    geometry.floatListAttribValue(0)
    geometry.intAttribValue(0)
    geometry.intListAttribValue(0)
    geometry.stringAttribValue(0)
    geometry.stringListAttribValue(0)
    geometry.dictAttribValue(0)
    geometry.dictListAttribValue(0)
