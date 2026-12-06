import hou

def check(camera: hou.Camera, prim: hou.CameraPrim) -> None:
    wrong_length_camera_cropMin: tuple[float, float, float] = camera.cropMin()
    wrong_item_camera_cropMin: str = camera.cropMin()[0]
    wrong_length_camera_cropMax: tuple[float, float, float] = camera.cropMax()
    wrong_item_camera_cropMax: str = camera.cropMax()[0]
    wrong_length_camera_windowMin: tuple[float, float, float] = camera.windowMin()
    wrong_item_camera_windowMin: str = camera.windowMin()[0]
    wrong_length_camera_windowMax: tuple[float, float, float] = camera.windowMax()
    wrong_item_camera_windowMax: str = camera.windowMax()[0]
    wrong_length_camera_clippingPlanes: tuple[float, float, float] = camera.clippingPlanes()
    wrong_item_camera_clippingPlanes: str = camera.clippingPlanes()[0]
    wrong_length_camera_shutter: tuple[float, float, float] = camera.shutter()
    wrong_item_camera_shutter: str = camera.shutter()[0]
    wrong_length_prim_cropMin: tuple[float, float, float] = prim.cropMin()
    wrong_item_prim_cropMin: str = prim.cropMin()[0]
    wrong_length_prim_cropMax: tuple[float, float, float] = prim.cropMax()
    wrong_item_prim_cropMax: str = prim.cropMax()[0]
    wrong_length_prim_windowMin: tuple[float, float, float] = prim.windowMin()
    wrong_item_prim_windowMin: str = prim.windowMin()[0]
    wrong_length_prim_windowMax: tuple[float, float, float] = prim.windowMax()
    wrong_item_prim_windowMax: str = prim.windowMax()[0]
    wrong_length_prim_clippingPlanes: tuple[float, float, float] = prim.clippingPlanes()
    wrong_item_prim_clippingPlanes: str = prim.clippingPlanes()[0]
    wrong_length_prim_shutter: tuple[float, float, float] = prim.shutter()
    wrong_item_prim_shutter: str = prim.shutter()[0]
