from typing import assert_type
from _pdg import _SharedServerInfo
import pdg


def checked(scheduler: pdg.SchedulerBase) -> None:
    integers: dict[str, int] = {"number": 7}
    strings: dict[str, str] = {"text": "checked"}
    arbitrary: dict[str, object] = {"value": object()}
    schema: _SharedServerInfo = {"name": "owned", "pid": 0, "host": "localhost", "port": 0}
    assert_type(scheduler.setSharedServerInfo("integers", integers), str)
    assert_type(scheduler.setSharedServerInfo("strings", strings), str)
    assert_type(scheduler.setSharedServerInfo("arbitrary", arbitrary), str)
    assert_type(scheduler.setSharedServerInfo("schema", schema), str)
