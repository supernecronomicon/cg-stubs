from typing import assert_type
import pdg
from pdg.types.schedulers.pythonscheduler import PythonScheduler


def checked(base: pdg.PyScheduler, scripted: PythonScheduler) -> None:
    first = base.submitAsJob("owned.hip", "/obj/owned")
    assert_type(first, str | tuple[str | None, object])
    if isinstance(first, str):
        assert_type(first.upper(), str)
    else:
        assert_type(first[0], str | None)
        identity = first[1]
        assert_type(identity, object)
        if isinstance(identity, int):
            assert_type(identity.bit_length(), int)
    second = scripted.submitAsJob("owned.hip", "/obj/owned")
    assert_type(second, str | tuple[str | None, object])
    if isinstance(second, tuple):
        assert_type(second[0], str | None)
        opaque = second[1]
        assert_type(opaque, object)
        if isinstance(opaque, str):
            assert_type(opaque.upper(), str)
        if isinstance(opaque, dict):
            value: object = opaque.get("answer")
            if isinstance(value, int):
                assert_type(value.bit_length(), int)
