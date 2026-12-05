from typing import Any, assert_type
import pdg


def read_scalar_values(item: pdg.WorkItem) -> None:
    # These shared declarations still leak Any; this fixture does not claim precision.
    assert_type(item.attribValue('integer', 0), Any)
    assert_type(item.attribValue('float', 1), Any)
    assert_type(item.attribValue('string', 0), Any)
    assert_type(item.attribArray('integer'), Any)
    assert_type(item.attribArray('float'), Any)
    assert_type(item.attribArray('string'), Any)
