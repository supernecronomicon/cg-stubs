from typing import assert_type
import pdg


def checked() -> None:
    values = pdg.kwargs()
    assert_type(values, dict[str, object] | None)
    assert_type(pdg.kwargs(None), dict[str, object] | None)
    assert_type(pdg.kwargs(""), object)
    value = pdg.kwargs("owned")
    assert_type(value, object)
    if isinstance(value, int):
        assert_type(value + 1, int)
    if values is not None:
        element = values["owned"]
        if isinstance(element, str):
            assert_type(element.upper(), str)
