from typing import assert_type
import pdg


def read_scalar_values(item: pdg.WorkItem) -> None:
    # Shared getters preserve arbitrary values; each use needs a checked narrowing.
    assert_type(item.attribValue('integer', 0), object)
    assert_type(item.attribValue('float', 1), object)
    assert_type(item.attribValue('string', 0), object)
    assert_type(item.attribArray('integer'), object)
    assert_type(item.attribArray('float'), object)
    assert_type(item.attribArray('string'), object)
