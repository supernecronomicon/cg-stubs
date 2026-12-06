from typing import assert_type
import hou


def checked(state: hou.HDAViewerStateModule, handle: hou.HDAViewerHandleModule) -> None:
    for module in (state, handle):
        value = module.number
        assert_type(value, object)
        if isinstance(value, int):
            assert_type(value.bit_length(), int)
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
