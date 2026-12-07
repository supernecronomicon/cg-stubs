"""Installed rejection callers; never executed."""
import hou

def exercise(geometry: hou.Geometry) -> None:
    geometry.setPointFloatAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setPointFloatAttribValuesFromString("buffer_probe", b"", float_type="Float32")
    geometry.setPointIntAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setPointIntAttribValuesFromString("buffer_probe", b"", int_type="Int32")
    geometry.setPrimFloatAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setPrimFloatAttribValuesFromString("buffer_probe", b"", float_type="Float32")
    geometry.setPrimIntAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setPrimIntAttribValuesFromString("buffer_probe", b"", int_type="Int32")
    geometry.setVertexFloatAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setVertexFloatAttribValuesFromString("buffer_probe", b"", float_type="Float32")
    geometry.setVertexIntAttribValuesFromString("buffer_probe", [1, 2, 3])
    geometry.setVertexIntAttribValuesFromString("buffer_probe", b"", int_type="Int32")
