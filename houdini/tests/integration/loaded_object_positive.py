from typing import assert_type
import pdg.types


def checked(text: str, data: bytes) -> None:
    value = pdg.types.loadPyObjectAttr("json", text)
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
    other = pdg.types.loadPyObjectAttr("json", data)
    assert_type(other, object)
