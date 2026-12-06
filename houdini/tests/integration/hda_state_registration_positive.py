from collections.abc import MutableMapping
import hou

def callback() -> None:
    pass

def checked(values: MutableMapping[str, object]) -> None:
    concrete: dict[str, object] = {"number": 7, "text": "checked"}
    hou.hda.setStateEventCallback(values, "typing_state", "typing_event", callback)
    hou.hda.setStateEventCallback(concrete, "typing_state", "typing_event", callback)
    hou.hda.setStateEventCallback(globals(), "typing_state", "typing_event", callback)
