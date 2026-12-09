from typing import assert_type
import hou

class VerbParameters(dict[str, hou.OptionMultiArgType]):
    pass

def check(verb: hou.OpVerb) -> None:
    entries: dict[str, hou.OptionMultiArgType] = {'t': (2, 3, 4)}
    assert_type(verb.setParms(entries), None)
    assert_type(verb.setParms(VerbParameters(entries)), None)
    assert_type(verb.setParms({}), None)
