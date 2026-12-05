"""Type-check only: object values are tested against the observed runtime behavior."""
import hou


def invalid_values(geometry: hou.Geometry) -> None:
    geometry.addAttrib(hou.attribType.Global, 'bad', object())
    geometry.setGlobalAttribValue('integer', object())
