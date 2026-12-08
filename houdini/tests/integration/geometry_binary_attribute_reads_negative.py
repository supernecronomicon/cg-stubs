import hou

def check(geometry: hou.Geometry) -> None:
    geometry.pointFloatAttribValuesAsString(7)
    geometry.pointFloatAttribValuesAsString('audit', float_type='bad')
    geometry.pointIntAttribValuesAsString(7)
    geometry.pointIntAttribValuesAsString('audit', int_type='bad')
    geometry.primFloatAttribValuesAsString(7)
    geometry.primFloatAttribValuesAsString('audit', float_type='bad')
    geometry.primIntAttribValuesAsString(7)
    geometry.primIntAttribValuesAsString('audit', int_type='bad')
    geometry.vertexFloatAttribValuesAsString(7)
    geometry.vertexFloatAttribValuesAsString('audit', float_type='bad')
    geometry.vertexIntAttribValuesAsString(7)
    geometry.vertexIntAttribValuesAsString('audit', int_type='bad')
