from typing import assert_type
import pdg
from pdg.node import PyNode


def checked(wrapper: PyNode) -> None:
    name = wrapper.name
    assert_type(name, object)
    if isinstance(name, str):
        assert_type(name.upper(), str)
    value = wrapper.__getattr__("context")
    assert_type(value, object)
    if isinstance(value, pdg.GraphContext):
        assert_type(value, pdg.GraphContext)
    getter = wrapper.__getattr__("port")
    if callable(getter):
        getter("typing_missing")
    assert_type(wrapper["known"], pdg.Port)
