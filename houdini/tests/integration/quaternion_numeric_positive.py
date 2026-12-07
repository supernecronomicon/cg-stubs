from typing import assert_type
import hou

q = hou.Quaternion((1.0, 2.0, 2.0, 4.0))
assert_type(q.conjugate(), hou.Quaternion)
assert_type(q.inverse(), hou.Quaternion)
assert_type(q.normalized(), hou.Quaternion)
assert_type(q.length(), float)
assert_type(q.dot(q), float)
