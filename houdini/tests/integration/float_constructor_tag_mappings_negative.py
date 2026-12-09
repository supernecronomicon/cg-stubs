from collections import UserDict
from types import MappingProxyType
import hou

def invalid_tags(proxy: MappingProxyType[str, str], user: UserDict[str, str]) -> None:
    hou.FloatParmTemplate('proxy', 'Proxy', 1, tags=proxy)
    hou.FloatParmTemplate('userdict', 'UserDict', 1, tags=user)
    hou.FloatParmTemplate('bad', 'Bad', 1, tags=17)
