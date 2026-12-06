import hou
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget


def check(node: hou.OpNode) -> None:
    icon: QIcon = hou.qt.Icon("BUTTONS_help")
    sized: QIcon = hou.qt.Icon("BUTTONS_help", 16)
    rectangular: QIcon = hou.qt.Icon("BUTTONS_help", 16, 24)
    keywords: QIcon = hou.qt.Icon(icon_name="BUTTONS_help", width=None, height=None)
    scaled: QIcon = hou.qt.Icon("BUTTONS_help", device_pixel_ratio=1.5)
    accent: QIcon = hou.qt.Icon("BUTTONS_help", accent_color_name="accent")
    tinted: QIcon = hou.qt.Icon("BUTTONS_help", tint_color_name="tint")
    positional: QIcon = hou.qt.Icon("BUTTONS_help", 16, 24, 2.0, "accent", "tint")
    optional: QIcon = hou.qt.Icon("BUTTONS_help", None, None, 1, None, None)
    dialog: QWidget = hou.qt.ParmDialog(node)
    configured: QWidget = hou.qt.ParmDialog(node, True, False, 2.0)
    named: QWidget = hou.qt.ParmDialog(the_node=node)
    nullable: QWidget = hou.qt.ParmDialog(the_node=None, showTitleBar=True, compact=True, labelsize=-1.0)
