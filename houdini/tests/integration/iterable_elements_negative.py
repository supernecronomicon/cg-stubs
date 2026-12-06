import pdg


def unchecked(value: object) -> None:
    if pdg.isIterable(value):
        for element in value:
            element.unsupported_typing_member()
