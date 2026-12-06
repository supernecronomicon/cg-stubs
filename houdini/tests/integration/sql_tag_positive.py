from typing import assert_type
import pdg
from pdg.types.utils.sql import get_by_data_tag


def checked(item: pdg.WorkItem | None) -> None:
    value = get_by_data_tag("typing_scalar", item)
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
    elif isinstance(value, str):
        assert_type(value.upper(), str)
    elif value is None:
        assert_type(value, None)
