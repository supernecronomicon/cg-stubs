from collections.abc import Iterable
from typing import assert_type
import pdg


def checked(value: object) -> None:
    if pdg.isIterable(value):
        assert_type(value, Iterable[object])
        for element in value:
            if isinstance(element, int):
                assert_type(element + 1, int)
