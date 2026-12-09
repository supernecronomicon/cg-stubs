from collections import UserDict
from types import MappingProxyType
import hou
def check(parameter: hou.Parm, invalid: dict[str, object]) -> None:
    entries: dict[str, int | bool | float | str] = {"value": 17}
    parameter.pressButton(17)
    parameter.pressButton(invalid)
    parameter.pressButton(MappingProxyType(entries))
    parameter.pressButton(UserDict(entries))
