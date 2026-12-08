from collections import UserDict
from types import MappingProxyType
import pdg

class DictSubclass(dict[str, int]):
    pass

def check(owner: pdg.AttributeOwner, plain: dict[str, int], subclass: DictSubclass, user: UserDict[str, int], proxy: MappingProxyType[str, int]) -> None:
    owner.setDictAttrib("payload", plain)
    owner.setDictAttrib("payload", subclass)
    owner.setDictAttrib("payload", user)
    owner.setDictAttrib("payload", proxy)
    owner.setDictAttrib("payload", [plain])
    owner.setDictAttrib("payload", [subclass])
    owner.setDictAttrib("payload", [user])
    owner.setDictAttrib("payload", [proxy])
