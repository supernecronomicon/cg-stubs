import hou


def reject_object_elements(geometry: hou.Geometry, attribute: hou.Attrib) -> None:
    geometry.addAttrib(hou.attribType.Global, 'bad', (1.0, object(), 3.0))
    geometry.setGlobalAttribValue(attribute, (1.0, object(), 3.0))
