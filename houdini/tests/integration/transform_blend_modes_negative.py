import hou

def unsupported(xforms: tuple[hou.Matrix4, hou.Matrix4]) -> None:
    # Checker-only forms: never execute these selectors in native Houdini.
    hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=-1, slerp_flip_mehtod=1)
    hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=2, slerp_flip_mehtod=1)
    hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=0, slerp_flip_mehtod=-1)
    hou.hmath.slerpTransforms(xforms, (.25,.75), slerp_method=0, slerp_flip_mehtod=2)
