"""Checker-only wrong-dimension and wrong-element viewport results."""
import hou

def check(camera: hou.GeometryViewportCamera) -> None:
    translation_wrong_width: tuple[float, float] = camera.translation()
    translation_wrong_element: tuple[str, str, str] = camera.translation()
    pivot_wrong_width: tuple[float, float] = camera.pivot()
    pivot_wrong_element: tuple[str, str, str] = camera.pivot()
    clipPlanes_wrong_width: tuple[float] = camera.clipPlanes()
    clipPlanes_wrong_element: tuple[str, str] = camera.clipPlanes()
    windowOffset_wrong_width: tuple[float] = camera.windowOffset()
    windowOffset_wrong_element: tuple[str, str] = camera.windowOffset()
    windowSize_wrong_width: tuple[float] = camera.windowSize()
    windowSize_wrong_element: tuple[str, str] = camera.windowSize()
