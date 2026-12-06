import hou
from typing import assert_type

def check(a: hou.Matrix2, b: hou.Matrix3, c: hou.Matrix4) -> None:
    assert_type(a.asTuple(), tuple[float, float, float, float])
    assert_type(a.asTupleOfTuples(), tuple[tuple[float, float], tuple[float, float]])
    assert_type(b.asTuple(), tuple[float, float, float, float, float, float, float, float, float])
    assert_type(b.asTupleOfTuples(), tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]])
    assert_type(c.asTuple(), tuple[float, float, float, float, float, float, float, float, float, float, float, float, float, float, float, float])
    assert_type(c.asTupleOfTuples(), tuple[tuple[float, float, float, float], tuple[float, float, float, float], tuple[float, float, float, float], tuple[float, float, float, float]])
