from typing import assert_type
import hou


class OwnedValue:
    def describe(self) -> str:
        return "owned"


def checked(editor: hou.NetworkEditor, owned: OwnedValue) -> None:
    context = editor.eventContextData()
    assert_type(context, dict[str, object])
    value = context["number"]
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value.bit_length(), int)
    text = context.get("text")
    if isinstance(text, str):
        assert_type(text.upper(), str)
    custom = context.get("owned")
    if isinstance(custom, OwnedValue):
        assert_type(custom.describe(), str)
    context["text"] = "ready"
    context["number"] = 7
    context["owned"] = owned
    outgoing: dict[str, object] = {"text": "ready", "number": 7, "owned": owned}
    assert_type(editor.pushEventContext("owned.context", outgoing), bool)
    assert_type(editor.pushEventContext("owned.context", context), bool)
