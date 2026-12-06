import hou
from PySide6.QtGui import QColor


def check(palette: hou.qt.ColorPalette, color: QColor) -> None:
    palette.color(index=0)
    palette.setColor(index=0, color=color)
    palette.setSelectedIndex(index=0)
    palette.color(ix="bad")
    palette.setColor(ix="bad", color=color)
    palette.setSelectedIndex(ix="bad")
    palette.setColor(ix=0, color="bad")
