import hou


def check(widget: hou.qt.SearchLineEdit) -> None:
    widget.init("search")
    widget.init(3)
    widget.init()
    widget.init(None, None)
    widget.init(icon=None)
