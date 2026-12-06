import hou


def unchecked(editor: hou.NetworkEditor, narrow: dict[str, int]) -> None:
    editor.eventContextData()["number"].bit_length()
    editor.pushEventContext("owned.context", narrow)
