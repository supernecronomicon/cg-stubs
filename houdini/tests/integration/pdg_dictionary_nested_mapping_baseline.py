from collections import UserDict
from types import MappingProxyType
import pdg

class DictSubclass(dict[str, int]):
    pass

def check(dictionary: pdg.Dictionary, plain: dict[str, int], subclass: DictSubclass, user: UserDict[str, int], proxy: MappingProxyType[str, int]) -> None:
    pdg.Dictionary({"payload": plain})
    pdg.Dictionary({"payload": subclass})
    pdg.Dictionary({"payload": user})
    pdg.Dictionary({"payload": proxy})
    pdg.Dictionary({"payload": [plain]})
    pdg.Dictionary({"payload": [subclass]})
    pdg.Dictionary({"payload": [user]})
    pdg.Dictionary({"payload": [proxy]})
    dictionary.fromDictionary({"payload": plain})
    dictionary.fromDictionary({"payload": subclass})
    dictionary.fromDictionary({"payload": user})
    dictionary.fromDictionary({"payload": proxy})
    dictionary.fromDictionary({"payload": [plain]})
    dictionary.fromDictionary({"payload": [subclass]})
    dictionary.fromDictionary({"payload": [user]})
    dictionary.fromDictionary({"payload": [proxy]})
