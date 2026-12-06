import hou
from typing import assert_type
from PySide6.QtGui import QColor


def check(palette: hou.qt.ColorPalette, color: QColor) -> None:
    assert_type(palette.setColor(ix=0, color=color), None)
    assert_type(palette.color(ix=0), QColor)
    assert_type(palette.setSelectedIndex(ix=0), None)
    assert_type(palette.setColor(0, color), None)
    assert_type(palette.color(0), QColor)
    assert_type(palette.setSelectedIndex(0), None)
