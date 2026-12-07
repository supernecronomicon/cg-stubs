from typing import assert_type
import hou
assert_type(hou.hmath.rand(0.125), float)
assert_type(hou.hmath.rand(seed=-3.5), float)
