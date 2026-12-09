from collections import UserDict
from collections.abc import Mapping
from types import MappingProxyType
import hou

def reject(verb: hou.OpVerb, invalid_values: Mapping[str, object]) -> None:
    entries: dict[str, hou.OptionMultiArgType] = {'t': (2, 3, 4)}
    verb.setParms(17)
    verb.setParms(invalid_values)
    verb.setParms(MappingProxyType(entries))
    verb.setParms(UserDict(entries))
