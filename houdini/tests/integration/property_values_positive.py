import pdg
from typing import assert_type

def check(attribute: pdg.AttributePyObject) -> None:
    value = attribute.values
    assert_type(value, object)
    if isinstance(value, str):
        assert_type(value.upper(), str)
    if isinstance(value, int):
        assert_type(value + 1, int)
