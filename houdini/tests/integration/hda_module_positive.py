from typing import assert_type
import hou


def checked(module: hou.HDAModule) -> None:
    number = module.number
    assert_type(number, object)
    if isinstance(number, int):
        assert_type(number + 1, int)
    text = module.__getattr__("text")
    assert_type(text, object)
    if isinstance(text, str):
        assert_type(text.upper(), str)
    payload = module.payload
    assert_type(payload, object)
    if isinstance(payload, dict):
        payload.keys()
    function = module.answer
    assert_type(function, object)
    if callable(function):
        function()
