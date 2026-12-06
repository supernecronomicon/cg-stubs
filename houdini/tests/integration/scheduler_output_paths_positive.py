from typing import assert_type
import pdg
from pdg.parms import resolveOutputFilenameParm


def check_path(scheduler: pdg.SchedulerBase, scripted: pdg.PyScheduler) -> None:
    assert_type(resolveOutputFilenameParm("/owned/render.exr", scheduler), str)
    assert_type(resolveOutputFilenameParm("/owned/render.exr", scripted), str)
