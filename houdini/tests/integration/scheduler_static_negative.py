"""Type-check only: reject incompatible static-cook overrides and arguments."""
import pdg
from pdg.node import PyNode
from pdg.types.schedulers.local import LocalScheduler


class WrongStaticFlag(LocalScheduler):
    def onStartCook(self, static: str, cook_set: list[pdg.Node | PyNode]) -> bool:
        return True


class WrongStaticNodes(LocalScheduler):
    def onStartCook(self, static: bool, cook_set: list[str]) -> bool:
        return True


def invalid(scheduler: LocalScheduler, node: pdg.Node) -> None:
    scheduler.onStartCook('true', [node])
    scheduler.onStartCook(True, ['node'])
