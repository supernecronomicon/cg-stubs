import hou


def incompatible(values: dict[str, int]) -> None:
    hou.hda.setStateEventCallback(values, "typing_state", "typing_event", lambda: None)
