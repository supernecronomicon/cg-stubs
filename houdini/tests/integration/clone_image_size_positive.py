"""Checker-only public clone result pair; never run against the SDK."""
from typing import assert_type
import hou

def check(connection: hou.clone.Connection) -> None:
    assert_type(connection.imageSize(), tuple[int, int])
    broad: tuple[int, ...] = connection.imageSize()
