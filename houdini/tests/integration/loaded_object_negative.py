import pdg.types


def unchecked(data: str) -> None:
    pdg.types.loadPyObjectAttr("json", data).unsupported_typing_member()
