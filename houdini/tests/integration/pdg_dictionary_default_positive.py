from typing import assert_never, assert_type
import pdg

class Fallback:
    pass

def check(values: pdg.Dictionary, fallback: Fallback, optional: Fallback | None) -> None:
    get_string = values.get("missing", "fallback")
    if get_string is None:
        assert_never(get_string)
    get_object = values.get("missing", fallback)
    if get_object is None:
        assert_never(get_object)
    pop_string = values.pop("missing", "fallback")
    if pop_string is None:
        assert_never(pop_string)
    pop_object = values.pop("missing", fallback)
    if pop_object is None:
        assert_never(pop_object)
    get_omitted = values.get("missing")
    if get_omitted is None:
        assert_type(get_omitted, None)
    get_none = values.get("missing", None)
    if get_none is None:
        assert_type(get_none, None)
    pop_omitted = values.pop("missing")
    if pop_omitted is None:
        assert_type(pop_omitted, None)
    pop_none = values.pop("missing", None)
    if pop_none is None:
        assert_type(pop_none, None)
    get_optional = values.get("missing", optional)
    if get_optional is None:
        assert_type(get_optional, None)
    pop_optional = values.pop("missing", optional)
    if pop_optional is None:
        assert_type(pop_optional, None)
