import hou


def unchecked(module: hou.HDAModule) -> None:
    module.__getattr__("number").unsupported_typing_member()
    module.number.unsupported_typing_member()
