import hou


def unchecked(state: hou.HDAViewerStateModule, handle: hou.HDAViewerHandleModule) -> None:
    state.__getattr__("number").unsupported_typing_member()
    state.number.unsupported_typing_member()
    handle.__getattr__("number").unsupported_typing_member()
    handle.number.unsupported_typing_member()
