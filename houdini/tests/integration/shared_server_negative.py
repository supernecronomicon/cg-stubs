import pdg


def invalid(scheduler: pdg.SchedulerBase) -> None:
    wrong_keys: dict[int, str] = {1: "checked"}
    scheduler.setSharedServerInfo("wrong", wrong_keys)
    scheduler.setSharedServerInfo("wrong", ["checked"])
