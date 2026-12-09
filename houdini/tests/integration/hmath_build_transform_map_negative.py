from collections import UserDict
from types import MappingProxyType
import hou

def reject(invalid_values: dict[str, object]) -> None:
    entries: dict[str, tuple[float, float, float]] = {'translate': (2.0, 3.0, 4.0)}
    hou.hmath.buildTransform(17)
    hou.hmath.buildTransform(invalid_values)
    hou.hmath.buildTransform(MappingProxyType(entries))
    hou.hmath.buildTransform(UserDict(entries))
