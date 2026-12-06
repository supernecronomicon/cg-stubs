import pdg
from pdg.types.schedulers.pythonscheduler import PythonScheduler


def unchecked(scheduler: PythonScheduler, port: pdg.Port) -> None:
    scheduler.evaluateWrapped(port, "typing_owned", {"value": 7}).bit_length()
