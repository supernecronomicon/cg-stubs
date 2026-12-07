"""Installed typing callers for documented geometry buffer forms; never executed."""
from array import array
from typing import assert_type
import hou

def exercise(geometry: hou.Geometry) -> None:
    float_three = array("f", [1.25, 2.5, 3.75])
    float_one = array("f", [1.25])
    int_three = array("i", [2, 4, 6])
    int_one = array("i", [2])
    assert_type(geometry.setPointFloatAttribValuesFromString("buffer_probe", float_three.tobytes(), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPointFloatAttribValuesFromString("buffer_probe", float_three, float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPointFloatAttribValuesFromString("buffer_probe", memoryview(float_three), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPointFloatAttribValuesFromString("buffer_probe", float_three.tobytes().decode("utf-8", errors="surrogateescape"), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPointIntAttribValuesFromString("buffer_probe", int_three.tobytes(), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPointIntAttribValuesFromString("buffer_probe", int_three, int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPointIntAttribValuesFromString("buffer_probe", memoryview(int_three), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPointIntAttribValuesFromString("buffer_probe", int_three.tobytes().decode("utf-8", errors="surrogateescape"), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPrimFloatAttribValuesFromString("buffer_probe", float_one.tobytes(), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPrimFloatAttribValuesFromString("buffer_probe", float_one, float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPrimFloatAttribValuesFromString("buffer_probe", memoryview(float_one), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPrimFloatAttribValuesFromString("buffer_probe", float_one.tobytes().decode("utf-8", errors="surrogateescape"), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setPrimIntAttribValuesFromString("buffer_probe", int_one.tobytes(), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPrimIntAttribValuesFromString("buffer_probe", int_one, int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPrimIntAttribValuesFromString("buffer_probe", memoryview(int_one), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setPrimIntAttribValuesFromString("buffer_probe", int_one.tobytes().decode("utf-8", errors="surrogateescape"), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setVertexFloatAttribValuesFromString("buffer_probe", float_three.tobytes(), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setVertexFloatAttribValuesFromString("buffer_probe", float_three, float_type=hou.numericData.Float32), None)
    assert_type(geometry.setVertexFloatAttribValuesFromString("buffer_probe", memoryview(float_three), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setVertexFloatAttribValuesFromString("buffer_probe", float_three.tobytes().decode("utf-8", errors="surrogateescape"), float_type=hou.numericData.Float32), None)
    assert_type(geometry.setVertexIntAttribValuesFromString("buffer_probe", int_three.tobytes(), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setVertexIntAttribValuesFromString("buffer_probe", int_three, int_type=hou.numericData.Int32), None)
    assert_type(geometry.setVertexIntAttribValuesFromString("buffer_probe", memoryview(int_three), int_type=hou.numericData.Int32), None)
    assert_type(geometry.setVertexIntAttribValuesFromString("buffer_probe", int_three.tobytes().decode("utf-8", errors="surrogateescape"), int_type=hou.numericData.Int32), None)
