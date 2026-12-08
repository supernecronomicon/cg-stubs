from collections import UserDict
from types import MappingProxyType
import pdg

class DictSubclass(dict[str, int]):
    pass

def check(dictionary: pdg.Dictionary, plain: dict[str, int], subclass: DictSubclass, user: UserDict[str, int], proxy: MappingProxyType[str, int]) -> None:
    pdg.Dictionary(plain)
    pdg.Dictionary(subclass)
    dictionary.fromDictionary(plain)
    dictionary.fromDictionary(subclass)
    pdg.Dictionary(user)
    pdg.Dictionary(proxy)
    dictionary.fromDictionary(user)
    dictionary.fromDictionary(proxy)
    pdg.Dictionary(user, skip_invalid=True)
    pdg.Dictionary(proxy, skip_invalid=True)
    dictionary.fromDictionary(user, skip_invalid=True)
    dictionary.fromDictionary(proxy, skip_invalid=True)
