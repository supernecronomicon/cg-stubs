from typing import assert_type
import pdg


def result(value: int, *, named: str) -> str:
    return named * value


def opaque(value: object, *, named: object) -> object:
    return named


def checked(scheduler: pdg.SchedulerBase, item: pdg.WorkItem) -> None:
    assert_type(scheduler.runOnMainThread(True, result, 2, named="checked", work_item=item), str | None)
    task = scheduler.runOnMainThread(False, result, 2, named="checked", work_item=None)
    assert_type(task, pdg.PyDeferredTask[str])
    assert_type(task.wait(), str | None)
    assert_type(scheduler.runOnMainThread(True, result, 2, named="checked"), str | None)
    assert_type(scheduler.runOnMainThread(True, opaque, {"answer": 23}, named=object(), work_item=item), object)
