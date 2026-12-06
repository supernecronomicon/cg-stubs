from collections import UserDict
from typing import assert_type
import hou


def callback(values: dict[str, object]) -> None:
    value = values["id"]
    assert_type(value, object)
    if isinstance(value, str):
        assert_type(value.upper(), str)
    label = values["label"]
    if isinstance(label, int):
        assert_type(label.bit_length(), int)


def checked(parser: hou.qt.XMLMenuParser) -> None:
    values: dict[str, object] = {"id": 3, "label": object()}
    menu = parser.generateMenu(values, actionitem_callback=callback)
    assert_type(menu, hou.qt.Menu)
    assert_type(parser.generateMenu(values, menu, callback), hou.qt.Menu)
    assert_type(parser.handleKeyPress("x", values, callback), bool)
    parser.generateMenu(UserDict[str, object]({"id": 7}), actionitem_callback=callback)
    hou.qt.createCheckBox(checked=True, toolTip="ready")
    hou.qt.createCheckBox("owned", checked=False, customProperty=object())
