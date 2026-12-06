import pdg


def unchecked(attribute: pdg.AttributePyObject) -> None:
    attribute.object.unsupported_typing_member()
