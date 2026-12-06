import hou

def check(tooltip: hou.qt.ToolTip, node: hou.OpNode) -> None:
    cleanup_hook = tooltip.__del__
    hou.qt.Icon("BUTTONS_help", device_pixel_ratio=1.5)
    hou.qt.Icon("BUTTONS_help", accent_color_name="accent")
    hou.qt.Icon("BUTTONS_help", tint_color_name="tint")
    hou.qt.ParmDialog(the_node=node)
