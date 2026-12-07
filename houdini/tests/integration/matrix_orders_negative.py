import hou
m3 = hou.Matrix3(1.0)
m4 = hou.Matrix4(1.0)
m3.extractRotates("invalid")
m4.extractRotates("invalid", "xyz")
m4.extractRotates("srt", "invalid")
m4.explode("invalid", "xyz")
m4.explode("srt", "invalid")
