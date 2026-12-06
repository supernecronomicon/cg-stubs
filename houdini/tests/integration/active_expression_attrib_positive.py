from typing import assert_type
import pdg


def checked(item: pdg.WorkItem) -> None:
    with item.makeActive():
        value = pdg.attrib("typing_integer", index=0)
        assert_type(value, object)
        if isinstance(value, int):
            assert_type(value + 1, int)
        assert_type(pdg.attrib("typing_dictionary", index=0), object)
