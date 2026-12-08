from collections import UserDict
from types import MappingProxyType
import pdg

class DictSubclass(dict[str, int]):
    pass

def check(dictionary: pdg.Dictionary, plain: dict[str, int], subclass: DictSubclass, user: UserDict[str, int], proxy: MappingProxyType[str, int]) -> None:
    dictionary.set("payload", {"inner": plain})
    dictionary.set("payload", {"inner": subclass})
    dictionary.set("payload", {"inner": user})
    dictionary.set("payload", {"inner": proxy})
    dictionary.set("payload", [{"inner": plain}])
    dictionary.set("payload", [{"inner": subclass}])
    dictionary.set("payload", [{"inner": user}])
    dictionary.set("payload", [{"inner": proxy}])
    dictionary.__setitem__("payload", {"inner": plain})
    dictionary.__setitem__("payload", {"inner": subclass})
    dictionary.__setitem__("payload", {"inner": user})
    dictionary.__setitem__("payload", {"inner": proxy})
    dictionary.__setitem__("payload", [{"inner": plain}])
    dictionary.__setitem__("payload", [{"inner": subclass}])
    dictionary.__setitem__("payload", [{"inner": user}])
    dictionary.__setitem__("payload", [{"inner": proxy}])
    dictionary.setDict("payload", {"inner": plain})
    dictionary.setDict("payload", {"inner": subclass})
    dictionary.setDict("payload", {"inner": user})
    dictionary.setDict("payload", {"inner": proxy})
    dictionary.setDictArray("payload", [{"inner": plain}])
    dictionary.setDictArray("payload", [{"inner": subclass}])
    dictionary.setDictArray("payload", [{"inner": user}])
    dictionary.setDictArray("payload", [{"inner": proxy}])
