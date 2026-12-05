"""Type-check only: the mixed list observed during a real local graph cook."""
from typing import assert_type

import pdg
from pdg.node import PyNode
from pdg.types.schedulers.local import LocalScheduler


class ObservedScheduler(LocalScheduler):
    def onStartCook(self, static: bool, cook_set: list[pdg.Node | PyNode]) -> bool:
        assert_type(static, bool)
        assert_type(cook_set, list[pdg.Node | PyNode])
        return super().onStartCook(static, cook_set)


def invoke(scheduler: LocalScheduler, native: pdg.Node, python: PyNode) -> None:
    assert_type(scheduler.onStartCook(False, [native, python]), bool)
