from typing import assert_type
import pdg
from pdg.types.schedulers.pythonscheduler import PythonScheduler


def checked(scheduler: PythonScheduler, port: pdg.Port) -> None:
    numbers: dict[str, int] = {"value": 7}
    texts: dict[str, str] = {"value": "checked"}
    value = scheduler.evaluateWrapped(port, "typing_owned", numbers)
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value.bit_length(), int)
    text = scheduler.evaluateWrapped(port, "typing_owned", texts)
    assert_type(text, object)
    if isinstance(text, str):
        assert_type(text.upper(), str)
    dictionaries: dict[str, dict[str, int]] = {"value": {"answer": 23}}
    mapping = scheduler.evaluateWrapped(port, "typing_owned", dictionaries)
    assert_type(mapping, object)
    if isinstance(mapping, dict):
        answer: object = mapping.get("answer")
        if isinstance(answer, int):
            assert_type(answer.bit_length(), int)
