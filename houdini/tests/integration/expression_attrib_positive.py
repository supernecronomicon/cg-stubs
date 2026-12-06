from typing import assert_type
import pdg


class DefaultValue:
    pass


def checked() -> None:
    assert_type(pdg.attrib("name"), object)
    assert_type(pdg.attrib("name", index=0), object)
    assert_type(pdg.attrib("name", default_value=DefaultValue()), object)
    value = pdg.attrib("name", default_value=7)
    if isinstance(value, int):
        assert_type(value + 1, int)
