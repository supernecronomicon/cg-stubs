from typing import assert_type
import pdg


def result(value: int, *, named: str) -> str:
    return named * value


def checked(scheduler: pdg.SchedulerBase, item: pdg.WorkItem, wait: bool) -> None:
    assert_type(scheduler.runOnMainThread(wait, result, 2, named="checked", work_item=None), str | pdg.PyDeferredTask[str] | None)
    assert_type(scheduler.runOnMainThread(wait, result, 2, named="checked", work_item=item), str | pdg.PyDeferredTask[str] | None)
    assert_type(scheduler.runOnMainThread(wait, result, 2, named="checked"), str | pdg.PyDeferredTask[str] | None)
    assert_type(scheduler.runOnMainThread(True, result, 2, named="checked", work_item=item), str | None)
    assert_type(scheduler.runOnMainThread(False, result, 2, named="checked", work_item=None), pdg.PyDeferredTask[str])
    assert_type(scheduler.runOnMainThread(True, result, 2, named="checked"), str | None)
    assert_type(scheduler.runOnMainThread(False, result, 2, named="checked"), pdg.PyDeferredTask[str])
