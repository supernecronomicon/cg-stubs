from typing import assert_type
import haio


class ProbeValue:
    def answer(self) -> int:
        return 23


def checked(transport: haio.AsyncioTransport) -> None:
    metadata = transport.get_extra_info("socket")
    assert_type(metadata, object)
    if isinstance(metadata, haio.TransportSocket):
        assert_type(metadata.fileno(), int)
    overridden = transport.get_extra_info("sockname", 7)
    assert_type(overridden, object)
    if isinstance(overridden, tuple):
        value: object = overridden[0]
        if isinstance(value, str):
            assert_type(value.upper(), str)
    payload: dict[str, int] = {"answer": 23}
    mapping = transport.get_extra_info("typing_missing", payload)
    assert_type(mapping, object)
    if isinstance(mapping, dict):
        answer: object = mapping.get("answer")
        if isinstance(answer, int):
            assert_type(answer.bit_length(), int)
    custom = transport.get_extra_info("typing_missing", ProbeValue())
    assert_type(custom, object)
    if isinstance(custom, ProbeValue):
        assert_type(custom.answer(), int)
