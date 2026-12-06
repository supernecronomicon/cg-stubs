import pdg.utils


def invalid() -> None:
    pdg.utils.TickTimer(0)
    pdg.utils.TickTimer(0, lambda: None, unexpected=True)
