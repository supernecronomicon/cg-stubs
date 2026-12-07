from typing import assert_type
import hou

def documented(xforms: tuple[hou.Matrix4, hou.Matrix4]) -> None:
    assert_type(hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=1, slerp_flip_mehtod=1), hou.Matrix4)
    assert_type(hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=0, slerp_flip_mehtod=1), hou.Matrix4)
    assert_type(hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=0, slerp_flip_mehtod=0), hou.Matrix4)
    assert_type(hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=1, slerp_flip_mehtod=0), hou.Matrix4)

def preserved_bool(xforms: tuple[hou.Matrix4, hou.Matrix4], method: bool, flip: bool) -> None:
    # Checker-only compatibility: native boolean dispatch has not been measured.
    assert_type(hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=method, slerp_flip_mehtod=flip), hou.Matrix4)
