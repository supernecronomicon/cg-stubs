from typing import assert_type
import pdg


def checked_search(item: pdg.WorkItem) -> None:
    value = pdg.findData(item, 'typing_integer')
    direct = pdg.findDirectData(item, 'typing_string')
    assert_type(value, object)
    assert_type(direct, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
    if isinstance(direct, str):
        assert_type(direct.upper(), str)
