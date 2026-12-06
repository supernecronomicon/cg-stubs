from typing import assert_type
from pdg.types.schedulers.prtractor import TaskSpooler


def checked(spooler: TaskSpooler, task: object) -> None:
    value = spooler.spool_task(task)
    assert_type(value, object)
    if isinstance(value, str):
        assert_type(value.upper(), str)
    if isinstance(value, int):
        assert_type(value.bit_length(), int)
