"""Static-only callers; no image function is executed by the checker."""
from typing import assert_type
import hou


def exercise(file_name: str) -> None:
    floats = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0)
    binary = bytes((255, 0, 0, 255, 0, 0, 255, 255))
    assert_type(hou.saveImageDataToFile(floats, 1, 2, file_name), None)
    assert_type(hou.saveImageDataToFile(binary, 1, 2, file_name), None)
    assert_type(hou.saveImageDataToFile(floats, 1, 2, file_name, False), None)
    assert_type(hou.saveImageDataToFile(floats, 1, 2, file_name, True), None)
    assert_type(hou.saveImageDataToFile(binary, 1, 2, file_name, False), None)
    assert_type(hou.saveImageDataToFile(binary, 1, 2, file_name, True), None)
