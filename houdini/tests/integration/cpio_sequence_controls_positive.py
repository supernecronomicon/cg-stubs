from typing import assert_type
import hou

def check(records: list[tuple[str, bytes]]) -> None:
    assert_type(hou.saveCPIODataToString(records), bytes)
    assert_type(hou.saveCPIODataToString(tuple(records)), bytes)
