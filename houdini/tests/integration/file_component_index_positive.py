"""Fixed field reads are a precision candidate; dynamic indexes retain the existing union."""
from typing import assert_type
import pdg

def field_types(file: pdg.File, index: int) -> None:
    assert_type(file[0], str)
    assert_type(file[1], str)
    assert_type(file[2], int)
    assert_type(file[3], bool)
    assert_type(file[index], str | int | bool)
