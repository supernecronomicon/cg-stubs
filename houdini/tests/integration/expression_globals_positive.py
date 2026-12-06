from typing import assert_type
import hou


def checked_expression_globals() -> None:
    values = hou.expressionGlobals()
    assert_type(values, dict[str, object])
    values['typing_owned_custom'] = object()
    values['typing_owned_none'] = None
    value = values['typing_owned_integer']
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
