from typing import assert_type
import hou

def check(cpio_bytes: list[tuple[str, bytes]], index_bytes: dict[str, bytes]) -> None:
    assert_type(hou.saveCPIODataToString(cpio_bytes), bytes)
    assert_type(hou.saveIndexDataToString(index_bytes), bytes)
