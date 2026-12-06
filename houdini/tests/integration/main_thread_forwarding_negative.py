import pdg


def result(value: int) -> int:
    return value


def unchecked(scheduler: pdg.SchedulerBase) -> None:
    scheduler.runOnMainThread(True, result, "wrong")
    scheduler.runOnMainThread(True, result, 2, work_item="wrong")
    value = scheduler.runOnMainThread(True, result, 2, work_item=None)
    if isinstance(value, int):
        value.upper()
