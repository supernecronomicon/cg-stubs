import hou

def check(a: hou.Matrix2, b: hou.Matrix3, c: hou.Matrix4) -> None:
    wrong_flat_a: tuple[float, float, float] = a.asTuple()
    wrong_rows_a: tuple[tuple[float, float]] = a.asTupleOfTuples()
    wrong_item_a: str = a.asTuple()[0]
    wrong_flat_b: tuple[float, float, float, float, float, float, float, float] = b.asTuple()
    wrong_rows_b: tuple[tuple[float, float, float], tuple[float, float, float]] = b.asTupleOfTuples()
    wrong_item_b: str = b.asTuple()[0]
    wrong_flat_c: tuple[float, float, float, float, float, float, float, float, float, float, float, float, float, float, float] = c.asTuple()
    wrong_rows_c: tuple[tuple[float, float, float, float], tuple[float, float, float, float], tuple[float, float, float, float]] = c.asTupleOfTuples()
    wrong_item_c: str = c.asTuple()[0]
