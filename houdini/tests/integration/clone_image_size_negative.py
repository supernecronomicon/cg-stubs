"""Annotation exclusions; not native rejection evidence."""
import hou

def check(connection: hou.clone.Connection) -> None:
    wrong_width: tuple[int, int, int] = connection.imageSize()
    wrong_element: tuple[str, str] = connection.imageSize()
