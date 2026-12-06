import pdg
from pdg.types.schedulers.pythonscheduler import PythonScheduler


def unchecked(base: pdg.PyScheduler, scripted: PythonScheduler) -> None:
    first = base.submitAsJob("owned.hip", "/obj/owned")
    if isinstance(first, tuple):
        first[1].bit_length()
    second = scripted.submitAsJob("owned.hip", "/obj/owned")
    if isinstance(second, tuple):
        second[1].upper()
