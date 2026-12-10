from collections import UserDict
from types import MappingProxyType
import hou

def check(parameter: hou.Parm) -> None:
    parameter.setPending(MappingProxyType({"owned_key": "owned_value"}))
    parameter.setPending(UserDict({"owned_key": "owned_value"}))
