from typing import assert_type
import pdg


def checked(attribute: pdg.AttributePyObject, arbitrary: object) -> None:
    value = attribute.object
    assert_type(value, object)
    if isinstance(value, dict):
        assert_type(len(value), int)
    attribute.object = 11
    attribute.object = {"nested": {"count": 7}}
    attribute.object = None
    attribute.object = arbitrary
