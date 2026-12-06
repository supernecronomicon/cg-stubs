from typing import assert_type
import pdg


def checked(attribute: pdg.AttributePyObject) -> None:
    value = attribute.queryP("integer")
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
