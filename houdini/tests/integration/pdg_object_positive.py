from typing import assert_type
import pdg


def read_python_values(item: pdg.WorkItem, attribute: pdg.AttributePyObject) -> None:
    assert_type(item.attribValue('python'), object)
    assert_type(item.attribArray('python'), object)
    assert_type(item.pyObjectAttribValue('python'), object)
    assert_type(attribute.value(), object)
    value = item.pyObjectAttribValue('python')
    if isinstance(value, dict):
        # Values still require their own checks; a key does not determine a type.
        count: object = value.get('count')
        if isinstance(count, int):
            assert_type(count + 1, int)
    scalar = item.attribValue('integer')
    if isinstance(scalar, int):
        assert_type(scalar + 1, int)
