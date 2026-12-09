from typing import assert_type
import hou

def check(values: list[hou.logging.LogEntry], path: str) -> None:
    assert_type(hou.logging.saveLogsToFile(values, path), None)
    assert_type(hou.logging.saveLogsToFile(tuple(values), path), None)
