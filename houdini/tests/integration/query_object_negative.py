import pdg


def unchecked(attribute: pdg.AttributePyObject) -> None:
    attribute.queryP("integer").unsupported_typing_member()
