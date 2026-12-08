from collections import UserDict
from types import MappingProxyType
import pdg

class DictSubclass(dict[str, int]):
    pass

def check(dictionary: pdg.Dictionary, plain: dict[str, int], subclass: DictSubclass, user: UserDict[str, int], proxy: MappingProxyType[str, int]) -> None:
    dictionary.set("payload", plain)
    dictionary.set("payload", subclass)
    dictionary.set("payload", user)
    dictionary.set("payload", proxy)
    dictionary.set("payload", [plain])
    dictionary.set("payload", [subclass])
    dictionary.set("payload", [user])
    dictionary.set("payload", [proxy])
    dictionary.__setitem__("payload", plain)
    dictionary.__setitem__("payload", subclass)
    dictionary.__setitem__("payload", user)
    dictionary.__setitem__("payload", proxy)
    dictionary.__setitem__("payload", [plain])
    dictionary.__setitem__("payload", [subclass])
    dictionary.__setitem__("payload", [user])
    dictionary.__setitem__("payload", [proxy])
    dictionary.setDict("payload", plain)
    dictionary.setDict("payload", subclass)
    dictionary.setDict("payload", user)
    dictionary.setDict("payload", proxy)
    dictionary.setDictArray("payload", [plain])
    dictionary.setDictArray("payload", [subclass])
    dictionary.setDictArray("payload", [user])
    dictionary.setDictArray("payload", [proxy])
