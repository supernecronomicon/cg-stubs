import hou

def check(camera: hou.Camera, primitive: hou.CameraPrim, grid: hou.NanoVDB) -> None:
    wrong_camera_length: tuple[int, int, int] = camera.resolution()
    wrong_primitive_length: tuple[int, int, int] = primitive.resolution()
    wrong_grid_length: tuple[int, int] = grid.resolution()
    wrong_camera_element: tuple[str, str] = camera.resolution()
    wrong_primitive_element: tuple[str, str] = primitive.resolution()
    wrong_grid_element: tuple[str, str, str] = grid.resolution()
