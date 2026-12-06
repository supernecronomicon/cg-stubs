import hou


def unchecked(parser: hou.qt.XMLMenuParser, narrow: dict[str, int]) -> None:
    parser.generateMenu(narrow)
    parser.handleKeyPress("x", narrow)
    parser.generateMenu({}, actionitem_callback=lambda values: values["id"].upper())
