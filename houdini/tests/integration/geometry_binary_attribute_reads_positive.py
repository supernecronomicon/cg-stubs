from typing import assert_type
import hou

def check(geometry: hou.Geometry) -> None:
    assert_type(geometry.pointFloatAttribValuesAsString('audit'), bytes)
    assert_type(geometry.pointFloatAttribValuesAsString('audit', float_type=hou.numericData.Float64), bytes)
    assert_type(geometry.pointIntAttribValuesAsString('audit'), bytes)
    assert_type(geometry.pointIntAttribValuesAsString('audit', int_type=hou.numericData.Int64), bytes)
    assert_type(geometry.primFloatAttribValuesAsString('audit'), bytes)
    assert_type(geometry.primFloatAttribValuesAsString('audit', float_type=hou.numericData.Float64), bytes)
    assert_type(geometry.primIntAttribValuesAsString('audit'), bytes)
    assert_type(geometry.primIntAttribValuesAsString('audit', int_type=hou.numericData.Int64), bytes)
    assert_type(geometry.vertexFloatAttribValuesAsString('audit'), bytes)
    assert_type(geometry.vertexFloatAttribValuesAsString('audit', float_type=hou.numericData.Float64), bytes)
    assert_type(geometry.vertexIntAttribValuesAsString('audit'), bytes)
    assert_type(geometry.vertexIntAttribValuesAsString('audit', int_type=hou.numericData.Int64), bytes)
