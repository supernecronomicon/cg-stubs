import pdg


def unchecked() -> None:
    pdg.kwargs("owned").unsupported_typing_member()
    values = pdg.kwargs()
    if values is not None:
        values["owned"].unsupported_typing_member()
