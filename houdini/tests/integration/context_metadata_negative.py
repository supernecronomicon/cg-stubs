import pdg


def unchecked(context: pdg.GraphContext) -> None:
    info = context.getSharedServerInfo("owned")
    if info is not None:
        info["port"].bit_length()
