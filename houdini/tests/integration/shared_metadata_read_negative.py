import pdg


def unchecked(scheduler: pdg.SchedulerBase) -> None:
    info = scheduler.getSharedServerInfo("owned")
    if info is not None:
        info["port"].bit_length()
