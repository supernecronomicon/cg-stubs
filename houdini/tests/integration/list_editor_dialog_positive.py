import hou
from typing import assert_type
from PySide6 import QtWidgets

def check(parent: QtWidgets.QWidget | None) -> None:
    assert_type(hou.qt.ListEditorDialog(), hou.qt.ListEditorDialog)
    assert_type(hou.qt.ListEditorDialog(parent), hou.qt.ListEditorDialog)
    assert_type(hou.qt.ListEditorDialog(parent=parent, strings=["a"], top_message="Top", bottom_message=None, allow_editing=True, allow_add_remove=False, allow_reorder=True, allow_empty_string=False, show_checkboxes=True, keep_sorted=False, initial_string="a", initial_check=True, exclusive_check=False, allow_empty_list=True), hou.qt.ListEditorDialog)
    assert_type(hou.qt.ListEditorDialog(None, strings=("a", "b")), hou.qt.ListEditorDialog)
