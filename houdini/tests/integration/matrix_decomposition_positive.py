from typing import assert_type
import hou
m = hou.Matrix4()
p = hou.Vector3()
assert_type(m.extractTranslates(), hou.Vector3)
assert_type(m.extractTranslates(transform_order="srt", pivot=p, pivot_rotate=p), hou.Vector3)
assert_type(m.extractScales(), hou.Vector3)
assert_type(m.extractScales(transform_order="srt", pivot=p, pivot_rotate=p), hou.Vector3)
assert_type(m.extractShears(), hou.Vector3)
assert_type(m.extractShears(transform_order="srt", pivot=p, pivot_rotate=p), hou.Vector3)
