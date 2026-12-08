import pdg


def reject_incompatible_results(dictionary: pdg.Dictionary) -> None:
    a: int = next(iter(dictionary.items()))
    b: int = next(iter(dictionary.keys()))
    c: bytes = next(iter(dictionary.values()))
    d: int = next(iter(dictionary))
