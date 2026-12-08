from typing import assert_type
import hou

def check(camera: hou.Camera, primitive: hou.CameraPrim, grid: hou.NanoVDB) -> None:
    assert_type(camera.resolution(), tuple[int, int])
    assert_type(primitive.resolution(), tuple[int, int])
    assert_type(grid.resolution(), tuple[int, int, int])
    broad_camera: tuple[int, ...] = camera.resolution()
    broad_primitive: tuple[int, ...] = primitive.resolution()
    broad_grid: tuple[int, ...] = grid.resolution()
