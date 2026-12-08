"""Checker-only wrong-dimension and wrong-element viewport sizes."""
import hou

def check(viewport: hou.GeometryViewport, viewer: hou.SceneViewer, settings: hou.GeometryViewportSettings) -> None:
    viewport_size_width: tuple[int, int, int] = viewport.size()
    viewport_size_element: tuple[str, str, str, str] = viewport.size()
    viewport_geometry_width: tuple[int, int, int] = viewport.geometry()
    viewport_geometry_element: tuple[str, str, str, str] = viewport.geometry()
    viewer_geometry_width: tuple[int, int, int] = viewer.geometry()
    viewer_geometry_element: tuple[str, str, str, str] = viewer.geometry()
    settings_spriteTextureLimit_width: tuple[int] = settings.spriteTextureLimit()
    settings_spriteTextureLimit_element: tuple[str, str] = settings.spriteTextureLimit()
    settings_textureMaxRes2D_width: tuple[int] = settings.textureMaxRes2D()
    settings_textureMaxRes2D_element: tuple[str, str] = settings.textureMaxRes2D()
    settings_textureMaxRes3D_width: tuple[int, int] = settings.textureMaxRes3D()
    settings_textureMaxRes3D_element: tuple[str, str, str] = settings.textureMaxRes3D()
