import hou

hou.AttribDataId().__setstate__("invalid")
hou.Matrix2().__setstate__("invalid")
hou.Matrix3().__setstate__("invalid")
hou.Matrix4().__setstate__("invalid")
hou.Vector2().__setstate__("invalid")
hou.Vector3().__setstate__("invalid")
hou.Vector4().__setstate__("invalid")
hou.Vector3().__getstate__().not_a_known_attribute()
hou.AttribDataId().__getstate__().not_a_known_attribute()
