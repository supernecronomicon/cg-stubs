import pdg.scheduler
import hou
from houtypes import ParmCallbackKwargs

def unchecked(kwargs: ParmCallbackKwargs, top: hou.TopNode) -> None:
    result = pdg.scheduler.submitGraphAsJob(kwargs, top, "checked", quiet=True)
    if isinstance(result, tuple):
        result[1].bit_length()
