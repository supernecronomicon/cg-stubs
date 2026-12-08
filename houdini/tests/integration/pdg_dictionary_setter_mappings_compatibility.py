from typing import TypedDict, Literal
import pdg
class Good(TypedDict):
    answer: int
class Bad(TypedDict):
    unsupported: object

def check(dictionary: pdg.Dictionary, good: Good, bad: Bad, literal_keys: dict[Literal["answer"], int], invalid: dict[str, object]) -> None:
    dictionary.set("payload", good)
    dictionary.set("payload", bad)
    dictionary.set("payload", literal_keys)
    dictionary.set("payload", invalid)
    dictionary.set("payload", [good])
    dictionary.set("payload", [bad])
    dictionary.set("payload", [literal_keys])
    dictionary.set("payload", [invalid])
    dictionary.__setitem__("payload", good)
    dictionary.__setitem__("payload", bad)
    dictionary.__setitem__("payload", literal_keys)
    dictionary.__setitem__("payload", invalid)
    dictionary.__setitem__("payload", [good])
    dictionary.__setitem__("payload", [bad])
    dictionary.__setitem__("payload", [literal_keys])
    dictionary.__setitem__("payload", [invalid])
    dictionary.setDict("payload", good)
    dictionary.setDict("payload", bad)
    dictionary.setDict("payload", literal_keys)
    dictionary.setDict("payload", invalid)
    dictionary.setDictArray("payload", [good])
    dictionary.setDictArray("payload", [bad])
    dictionary.setDictArray("payload", [literal_keys])
    dictionary.setDictArray("payload", [invalid])
