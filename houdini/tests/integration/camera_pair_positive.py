import hou
from typing import assert_type

def check(camera: hou.Camera, prim: hou.CameraPrim) -> None:
    assert_type(camera.cropMin(), tuple[float, float])
    assert_type(camera.cropMax(), tuple[float, float])
    assert_type(camera.windowMin(), tuple[float, float])
    assert_type(camera.windowMax(), tuple[float, float])
    assert_type(camera.clippingPlanes(), tuple[float, float])
    assert_type(camera.shutter(), tuple[float, float])
    assert_type(prim.cropMin(), tuple[float, float])
    assert_type(prim.cropMax(), tuple[float, float])
    assert_type(prim.windowMin(), tuple[float, float])
    assert_type(prim.windowMax(), tuple[float, float])
    assert_type(prim.clippingPlanes(), tuple[float, float])
    assert_type(prim.shutter(), tuple[float, float])
