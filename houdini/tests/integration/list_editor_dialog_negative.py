import hou
from PySide6 import QtCore

def check(flags: QtCore.Qt.WindowType) -> None:
    hou.qt.ListEditorDialog(window_type=flags)
    hou.qt.ListEditorDialog(None, flags)
    hou.qt.ListEditorDialog(None, flags, ["a"])
    hou.qt.ListEditorDialog(strings=[1])
    hou.qt.ListEditorDialog(allow_editing="yes")
    hou.qt.ListEditorDialog(parent=1)
