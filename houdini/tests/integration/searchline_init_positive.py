from typing import assert_type

import hou
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLineEdit, QWidget


class Search(hou.qt.SearchLineEdit):
    pass


def check(widget: hou.qt.SearchLineEdit, icon: QIcon, parent: QWidget) -> None:
    assert_type(widget.init(icon), None)
    assert_type(widget.init(None), None)
    assert_type(widget.allowSearchBackward(), bool)
    assert_type(widget.setAllowSearchBackward(True), None)
    default: QLineEdit = hou.qt.SearchLineEdit()
    icon_only: QLineEdit = hou.qt.SearchLineEdit(icon)
    text: QLineEdit = hou.qt.SearchLineEdit("search")
    empty: QLineEdit = hou.qt.SearchLineEdit(None)
    parented: QLineEdit = hou.qt.SearchLineEdit(icon, parent)
    keywords: QLineEdit = hou.qt.SearchLineEdit(icon=icon, parent=parent)
    parent_keyword: QLineEdit = hou.qt.SearchLineEdit(parent=parent)
    subclass: QLineEdit = Search(icon=icon, parent=parent)
