"""Checker-only viewport and texture dimensions; never execute against the SDK."""
from typing import assert_type
import hou

def check(viewport: hou.GeometryViewport, viewer: hou.SceneViewer, settings: hou.GeometryViewportSettings) -> None:
    assert_type(viewport.size(), tuple[int, int, int, int])
    assert_type(viewport.geometry(), tuple[int, int, int, int])
    assert_type(viewer.geometry(), tuple[int, int, int, int])
    assert_type(settings.spriteTextureLimit(), tuple[int, int])
    assert_type(settings.textureMaxRes2D(), tuple[int, int])
    assert_type(settings.textureMaxRes3D(), tuple[int, int, int])
    viewport_size: tuple[int, ...] = viewport.size()
    viewport_geometry: tuple[int, ...] = viewport.geometry()
    viewer_geometry: tuple[int, ...] = viewer.geometry()
    settings_spriteTextureLimit: tuple[int, ...] = settings.spriteTextureLimit()
    settings_textureMaxRes2D: tuple[int, ...] = settings.textureMaxRes2D()
    settings_textureMaxRes3D: tuple[int, ...] = settings.textureMaxRes3D()
