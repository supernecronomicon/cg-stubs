"""Checker-only fixed viewport-camera tuple results; never execute against the SDK."""
from typing import assert_type
import hou

def check(camera: hou.GeometryViewportCamera) -> None:
    assert_type(camera.translation(), tuple[float, float, float])
    assert_type(camera.pivot(), tuple[float, float, float])
    assert_type(camera.clipPlanes(), tuple[float, float])
    assert_type(camera.windowOffset(), tuple[float, float])
    assert_type(camera.windowSize(), tuple[float, float])
    translation: tuple[float, ...] = camera.translation()
    pivot: tuple[float, ...] = camera.pivot()
    clips: tuple[float, ...] = camera.clipPlanes()
    offset: tuple[float, ...] = camera.windowOffset()
    size: tuple[float, ...] = camera.windowSize()
