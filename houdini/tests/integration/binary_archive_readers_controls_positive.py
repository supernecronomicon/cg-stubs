from typing import assert_type
import hou

def check(data: bytes, text: str) -> None:
    assert_type(hou.loadCPIODataFromString(data), tuple[tuple[str, bytes], ...])
    assert_type(hou.loadCPIODataFromString(text), tuple[tuple[str, bytes], ...])
    assert_type(hou.loadIndexDataFromString(data), dict[str, bytes])
