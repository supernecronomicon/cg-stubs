import pdg
from pdg.parms import resolveOutputFilenameParm


def check_path(scheduler: pdg.SchedulerBase) -> None:
    resolveOutputFilenameParm(12, scheduler)
    resolveOutputFilenameParm("/owned/render.exr", None)
    resolveOutputFilenameParm("/owned/render.exr", "not a scheduler")
    resolveOutputFilenameParm("/owned/render.exr")
