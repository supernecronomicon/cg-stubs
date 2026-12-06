import hou


def check(node: hou.OpNode) -> None:
    hou.qt.Icon("BUTTONS_help", device_pixel_ratio="two")
    hou.qt.Icon("BUTTONS_help", accent_color_name=3)
    hou.qt.Icon("BUTTONS_help", tint_color_name=False)
    hou.qt.Icon("BUTTONS_help", None, None, 1.0, None, None, "extra")
    hou.qt.Icon("BUTTONS_help", unknown=True)
    hou.qt.ParmDialog(node=node)
    hou.qt.ParmDialog(the_node="node")
    hou.qt.ParmDialog(node, False, False, -1.0, "extra")
