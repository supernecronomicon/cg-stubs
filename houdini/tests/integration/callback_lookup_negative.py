import pdg
from pdg.node import PyNode


def unchecked(wrapper: PyNode) -> None:
    wrapper.__getattr__("name").unsupported_typing_member()
    wrapper.name.unsupported_typing_member()
