from typing import assert_type
import pdg


def checked(context: pdg.GraphContext) -> None:
    info = context.getSharedServerInfo("owned")
    if info is None:
        return
    value = info["number"]
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value.bit_length(), int)
    text = info.get("text")
    assert_type(text, object)
    if isinstance(text, str):
        assert_type(text.upper(), str)
