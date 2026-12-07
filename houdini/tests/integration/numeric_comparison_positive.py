from typing import assert_type
import hou

def accepted(a: hou.Vector2, b: hou.Vector2, c: hou.Vector3, d: hou.Vector3, e: hou.Vector4, f: hou.Vector4, g: hou.Quaternion, h: hou.Quaternion) -> None:
    assert_type(a.almostEqual(b), bool)
    assert_type(a.almostEqual(b, tolerance=0.00001), bool)
    assert_type(c.almostEqual(d), bool)
    assert_type(c.almostEqual(d, tolerance=0.00001), bool)
    assert_type(e.almostEqual(f), bool)
    assert_type(e.almostEqual(f, tolerance=0.00001), bool)
    assert_type(g.isAlmostEqual(h), bool)
    assert_type(g.isAlmostEqual(h, tolerance=0.00001), bool)
    assert_type(g.almostEqual(h), bool)
    assert_type(g.almostEqual(h, tolerance=0.00001), bool)
