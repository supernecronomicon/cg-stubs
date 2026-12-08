from typing import TypedDict, Literal
import pdg

class Integers(TypedDict):
    answer: int

class Mixed(TypedDict):
    answer: int
    label: str

class Dynamic(TypedDict):
    answer: object

class Key(str):
    pass

def check(dictionary: pdg.Dictionary, integers: Integers, mixed: Mixed, dynamic: Dynamic, keys: dict[Key, int], literal_keys: dict[Literal["answer"], int]) -> None:
    pdg.Dictionary(integers)
    pdg.Dictionary(mixed)
    dictionary.fromDictionary(integers)
    dictionary.fromDictionary(mixed)
    pdg.Dictionary(integers, skip_invalid=True)
    pdg.Dictionary(mixed, skip_invalid=True)
    pdg.Dictionary(dynamic, skip_invalid=True)
    dictionary.fromDictionary(integers, skip_invalid=True)
    dictionary.fromDictionary(mixed, skip_invalid=True)
    dictionary.fromDictionary(dynamic, skip_invalid=True)
    pdg.Dictionary(keys)
    pdg.Dictionary(literal_keys)
    dictionary.fromDictionary(keys)
    dictionary.fromDictionary(literal_keys)
