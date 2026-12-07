"""Checker-only misuse shapes, never native calls."""
import hou


def exercise(file_name: str, invalid: object) -> None:
    binary = bytes((255, 0, 0, 255, 0, 0, 255, 255))
    hou.saveImageDataToFile(invalid, 1, 2, file_name)
    hou.saveImageDataToFile(binary, "one", 2, file_name)
    hou.saveImageDataToFile(binary, 1, 2, file_name, "yes")
