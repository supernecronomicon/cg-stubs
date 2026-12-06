from pdg.types.schedulers.prtractor import TaskSpooler


def unchecked(spooler: TaskSpooler, task: object) -> None:
    spooler.spool_task(task).bit_length()
